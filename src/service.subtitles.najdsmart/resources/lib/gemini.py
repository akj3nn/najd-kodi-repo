# -*- coding: utf-8 -*-
"""One place for every Gemini call: model fallback, 'thinking' switched off,
and careful handling of the free-tier limits (429):
  - per-minute limit  → wait the time Google asks for, once;
  - per-day / quota   → mark that model used up for today and try the next model;
  - every model used up → raise QuotaExhausted (callers keep the subtitle as it is)."""
import json
import re
import threading
import time

from .common import http, HttpError, log, setting, cache_get, cache_put

API = 'https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent'
LIST = 'https://generativelanguage.googleapis.com/v1beta/models?pageSize=200'
# Flash-Lite أولاً (أوسع حد مجاني)، ثم Flash، ثم Gemma بنفس المفتاح: حده المجاني 14,400 طلب يومياً
FALLBACKS = ['gemini-flash-lite-latest', 'gemini-2.5-flash-lite', 'gemini-flash-latest']
GEMMA = ['gemma-3-27b-it', 'gemma-3-12b-it']
GEMMA_MAX_CHARS = 9000         # حد Gemma المجاني 15 ألف رمز في الدقيقة: الطلب الكبير يُقسَّم
# الحد اليومي المعروف (يتعلمه نجد من رد Google عند انتهاء الحد، وهذه البداية فقط)
KNOWN_LIMITS = (('gemma', 14400), ('flash-lite', 0), ('flash', 20))


class QuotaExhausted(Exception):
    pass


class TooBig(ValueError):
    """الطلب أكبر مما يحتمله Gemma: المستدعي يقسم الأسطر نصفين ويعيد."""


class RateLimited(Exception):
    """The per-MINUTE limit was hit (not the daily one): wait `delay` seconds and retry."""
    def __init__(self, delay):
        Exception.__init__(self, 'rate limited, retry in %ds' % delay)
        self.delay = delay


_lock = threading.Lock()
_no_think = {}          # model -> False when it refuses thinkingConfig


def _day():
    return time.strftime('%Y%m%d', time.gmtime(time.time() - 8 * 3600))   # resets ~midnight Pacific


def _exhausted():
    c = cache_get('gemini_quota_%s.json' % _day(), 86400)
    try:
        return set(json.loads(c.decode('utf-8'))) if c else set()
    except ValueError:
        return set()


def _mark_exhausted(model):
    with _lock:
        s = _exhausted()
        s.add(model)
        cache_put('gemini_quota_%s.json' % _day(), json.dumps(sorted(s)))


def _discovered():
    """النماذج المتاحة لهذا المفتاح (تُقرأ مرة في اليوم): أحدث Flash-Lite أولاً."""
    c = cache_get('gemini_models_%s.json' % _day(), 86400)
    if c:
        try:
            return json.loads(c.decode('utf-8'))
        except ValueError:
            pass
    from . import llm
    key = llm.key_for('gemini')
    if not key:
        return []
    try:
        data = http(LIST, headers={'x-goog-api-key': key}, timeout=20, retries=0)
    except Exception as e:
        log('Gemini: model list failed: %s' % e)
        return []
    names = []
    for m in data.get('models') or []:
        n = (m.get('name') or '').replace('models/', '')
        if 'generateContent' not in (m.get('supportedGenerationMethods') or []):
            continue
        if re.search(r'preview|exp|tts|image|live|audio|thinking|embed|robotics|computer|learnlm|nano', n):
            continue
        names.append(n)

    def ver(n):
        m = re.search(r'gemini-(\d+(?:\.\d+)?)', n)
        return float(m.group(1)) if m else 0.0
    lite = sorted([n for n in names if 'flash-lite' in n and not n.endswith('latest')], key=ver, reverse=True)
    gemma = [g for g in GEMMA if g in names]
    out = lite[:2] + gemma
    cache_put('gemini_models_%s.json' % _day(), json.dumps(out))
    return out


def models():
    chosen = (setting('gemini_model', '') or '').strip()
    order = []
    if chosen and chosen != 'gemini-flash-latest':      # old default → prefer Lite now
        order.append(chosen)
    found = _discovered()
    for m in [x for x in found if 'gemma' not in x] + FALLBACKS + \
            ([x for x in found if 'gemma' in x] or GEMMA):
        if m not in order:
            order.append(m)
    dead = _exhausted()
    return [m for m in order if m not in dead]


def big_model_left():
    """بقي نموذج Gemini كبير (ليس Gemma) لم ينفد حده اليوم."""
    return any('gemma' not in m for m in models())


# ------------------------------------------------------------------ عداد الاستهلاك
def _usage():
    c = cache_get('ai_usage_%s.json' % _day(), 86400)
    try:
        return json.loads(c.decode('utf-8')) if c else {}
    except ValueError:
        return {}


def _limits():
    c = cache_get('ai_limits.json', 60 * 86400)
    try:
        return json.loads(c.decode('utf-8')) if c else {}
    except ValueError:
        return {}


def count(name, n=1):
    """طلب ناجح واحد على نموذج أو خدمة (يُحفظ لليوم الحالي)."""
    with _lock:
        u = _usage()
        u[name] = u.get(name, 0) + n
        cache_put('ai_usage_%s.json' % _day(), json.dumps(u))
        used = u[name]
    lim = limit_of(name)
    if lim and lim < 1000 and used == lim - 3:
        try:
            from .common import notify
            notify('بقي 3 طلبات من %s اليوم، وبعدها يكمل نجد بنموذج احتياطي' % name, seconds=5)
        except Exception:
            pass


def _learn_limit(model, body):
    """Google تذكر الحد في رسالة الخطأ (limit: 20): نحفظه، ونعتبره مستهلكاً بالكامل."""
    m = re.search(r'limit:\s*(\d+)', body or '')
    if not m:
        return
    lim = int(m.group(1))
    with _lock:
        L = _limits()
        L[model] = lim
        cache_put('ai_limits.json', json.dumps(L))
        u = _usage()
        u[model] = max(u.get(model, 0), lim)
        cache_put('ai_usage_%s.json' % _day(), json.dumps(u))


def limit_of(name):
    lim = _limits().get(name)
    if lim:
        return lim
    for part, n in KNOWN_LIMITS:
        if part in name:
            return n or None
    return None


def reset_time():
    """وقت تجدد الحد اليومي بتوقيت الجهاز (منتصف الليل في كاليفورنيا)."""
    now = time.time()
    nxt = (int((now - 8 * 3600) // 86400) + 1) * 86400 + 8 * 3600
    return time.strftime('%H:%M', time.localtime(nxt))


def usage_lines():
    """أسطر العداد للإعدادات والتقرير: «Gemini flash-lite: 7 من 20»."""
    u = _usage()
    dead = _exhausted()
    out = []
    for name in sorted(u, key=lambda n: -u[n]):
        lim = limit_of(name)
        label = name if ':' in name else ('Gemma ' + name.replace('gemma-', '') if 'gemma' in name
                                          else 'Gemini ' + name.replace('gemini-', ''))
        line = '%s: %d%s' % (label, u[name], (' من %d' % lim) if lim else ' طلباً')
        if name in dead:
            line += ' (انتهى اليوم)'
        out.append(line)
    return out


def all_used_up():
    return not models()


def _retry_delay(body):
    m = re.search(r'"retryDelay"\s*:\s*"(\d+(?:\.\d+)?)s"', body or '')
    return float(m.group(1)) if m else None


def _gemma_body(body):
    """Gemma لا يقبل تعليمات النظام ولا وضع JSON: تُدمج التعليمات في رسالة المستخدم."""
    req = json.loads(json.dumps(body))
    sys_txt = ' '.join(p.get('text', '') for p in (req.pop('systemInstruction', None) or {}).get('parts', []))
    if sys_txt and req.get('contents'):
        first = req['contents'][0].setdefault('parts', [{}])
        first[0]['text'] = sys_txt + '\n\n' + first[0].get('text', '') + \
            '\n\nأعد JSON فقط، دون أي شرح ودون ```.'
    gc = req.setdefault('generationConfig', {})
    for k in ('responseMimeType', 'responseSchema', 'thinkingConfig'):
        gc.pop(k, None)
    gc['maxOutputTokens'] = 8192
    return req


# per-model request "shape" that the model accepted: drop optional parts on 400
_LADDER = ('full', 'no_think', 'no_schema', 'plain')


def _load_shapes():
    c = cache_get('gemini_shapes.json', 30 * 86400)
    try:
        return json.loads(c.decode('utf-8')) if c else {}
    except ValueError:
        return {}


_shape = _load_shapes()      # remembered across restarts: no wasted first request


def _shape_body(body, level):
    req = json.loads(json.dumps(body))
    gc = req.setdefault('generationConfig', {})
    if level in ('full', 'no_think'):
        gc.setdefault('maxOutputTokens', 32768)  # long Arabic answers must not be cut off
    if level == 'full':
        gc['thinkingConfig'] = {'thinkingBudget': 0}
    if level in ('no_schema', 'plain'):
        gc.pop('responseSchema', None)
    if level == 'plain':
        gc.pop('responseMimeType', None)
        if not gc:
            req.pop('generationConfig', None)
    return req


def generate(body, timeout=90):
    """POST generateContent with fallbacks. Returns the text of the answer."""
    from . import llm
    key = llm.key_for('gemini')
    if not key:
        raise Exception('no_key')
    tried = []
    last_err = None
    minute_wait = 0
    for model in models():
        if 'gemma' in model:
            text_len = sum(len(p.get('text', '')) for c in body.get('contents', [])
                           for p in c.get('parts', []))
            text_len += sum(len(p.get('text', '')) for p in (body.get('systemInstruction') or {}).get('parts', []))
            if text_len > GEMMA_MAX_CHARS:
                raise TooBig('too big for %s (%d chars)' % (model, text_len))
            body = _gemma_body(body)
        start = _LADDER.index(_shape.get(model, 'plain' if 'gemma' in model else 'full'))
        level_i = start
        waited = False
        while level_i < len(_LADDER):
            level = _LADDER[level_i]
            req = _shape_body(body, level)
            try:
                resp = http(API % model, json_body=req, headers={'x-goog-api-key': key},
                            timeout=timeout, retries=0)
                parts = resp['candidates'][0]['content']['parts']
                try:
                    count(model)
                except Exception:
                    pass
                if _shape.get(model) != level:
                    _shape[model] = level
                    log('Gemini %s works with request shape: %s' % (model, level))
                    try:
                        cache_put('gemini_shapes.json', json.dumps(_shape))
                    except Exception:
                        pass
                text = ''.join(p.get('text', '') for p in parts if not p.get('thought')).strip()
                if text and text[0] not in '[{':    # fenced / chatty answer: cut out the JSON
                    m = re.search(r'(\[.*\]|\{.*\})', text, re.S)
                    text = m.group(1) if m else text
                return text
            except HttpError as e:
                b = (e.body or '').lower()
                last_err = e
                if e.code == 400 and ('invalid' in b or 'think' in b or 'schema' in b):
                    log('Gemini %s rejected shape %s: %s' % (model, level, (e.body or '')[:160]))
                    level_i += 1           # drop the next optional part and retry
                    continue
                if e.code == 429:
                    per_minute = 'perminute' in b.replace('_', '').replace(' ', '') or 'per minute' in b
                    delay = _retry_delay(e.body)
                    if per_minute and not waited and (delay is None or delay <= 70):
                        waited = True
                        time.sleep(delay or 20)
                        continue
                    log('Gemini %s: quota used up (%s)' % (model, 'minute' if per_minute else 'day'))
                    if per_minute:
                        minute_wait = max(minute_wait, delay or 60)
                    else:
                        _mark_exhausted(model)
                        _learn_limit(model, e.body)
                    tried.append(model)
                    break
                if e.code == 404 or (e.code == 400 and 'not supported' in b):
                    tried.append(model)
                    break
                if e.code in (500, 503, 504):          # overloaded: short pause, once, then next model
                    if not waited:
                        waited = True
                        time.sleep(3)
                        continue
                    log('Gemini %s overloaded (%s) — trying the next model' % (model, e.code))
                    tried.append(model)
                    break
                raise
        else:
            tried.append(model)            # every shape rejected → try the next model
    if last_err is not None and getattr(last_err, 'code', 0) in (400, 500, 503, 504):
        raise last_err
    if minute_wait:
        raise RateLimited(int(minute_wait))      # only the per-minute limit: not used up today
    raise QuotaExhausted('all models used up: %s' % ', '.join(tried))
