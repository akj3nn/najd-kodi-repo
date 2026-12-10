# -*- coding: utf-8 -*-
"""حالة الجو لشاشة التوقف.

تُجلب من Open-Meteo (مجانية، بلا مفتاح ولا تسجيل) بإحداثيات المدينة المختارة في الإضافة،
وتُحفظ نسخة في مجلد الإضافة وتتحدّث كل 30 دقيقة. إذا ما فيه إنترنت تُرجع None
وتبقى شاشة التوقف مثل ما هي بدون تأثيرات، والمواقيت نفسها ما تحتاج إنترنت أبدًا.
"""
import json
import os
import time

try:
    from urllib.request import urlopen, Request
except ImportError:          # pragma: no cover
    from urllib2 import urlopen, Request

REFRESH = 30 * 60            # كل نصف ساعة
STALE = 3 * 3600             # نسخة أقدم من 3 ساعات ما نعرضها
TIMEOUT = 8
DUST_LIMIT = 150             # ميكروغرام/م³ — فوقها نعتبر الجو مغبر
FORECAST = ('https://api.open-meteo.com/v1/forecast?latitude=%.4f&longitude=%.4f'
            '&current=temperature_2m,weather_code,cloud_cover,is_day&timezone=auto')
AIR = ('https://air-quality-api.open-meteo.com/v1/air-quality?latitude=%.4f&longitude=%.4f'
       '&current=dust')

# الأنواع اللي تفهمها شاشة التوقف
KINDS = ('clear', 'partly', 'cloudy', 'fog', 'dust', 'drizzle', 'rain', 'storm', 'snow')


def kind_of(code, dust=None):
    """رمز WMO من Open-Meteo -> نوع واحد من KINDS."""
    try:
        code = int(code)
    except (TypeError, ValueError):
        return None
    if code >= 95:
        k = 'storm'
    elif code in (71, 73, 75, 77, 85, 86):
        k = 'snow'
    elif code in (61, 63, 65, 66, 67, 80, 81, 82):
        k = 'rain'
    elif code in (51, 53, 55, 56, 57):
        k = 'drizzle'
    elif code in (45, 48):
        k = 'fog'
    elif code == 3:
        k = 'cloudy'
    elif code in (1, 2):
        k = 'partly'
    else:
        k = 'clear'
    # الغبار ما له رمز في WMO، فنأخذه من جودة الهواء إذا الجو مو ممطر
    if dust is not None and dust >= DUST_LIMIT and k in ('clear', 'partly', 'cloudy', 'fog'):
        k = 'dust'
    return k


def _get(url):
    req = Request(url, headers={'User-Agent': 'Kodi-NajdPrayer'})
    resp = urlopen(req, timeout=TIMEOUT)
    try:
        return json.loads(resp.read().decode('utf-8'))
    finally:
        resp.close()


def fetch(lat, lon):
    """يرجّع {'kind','temp','at','lat','lon'} أو يرفع استثناء لو فشل الاتصال."""
    cur = _get(FORECAST % (lat, lon)).get('current') or {}
    dust = None
    try:
        dust = (_get(AIR % (lat, lon)).get('current') or {}).get('dust')
    except Exception:
        pass                  # جودة الهواء إضافية، فشلها ما يوقف الباقي
    kind = kind_of(cur.get('weather_code'), dust)
    if not kind:
        raise ValueError('no weather code')
    temp = cur.get('temperature_2m')
    return {'kind': kind, 'temp': None if temp is None else int(round(float(temp))),
            'at': time.time(), 'lat': round(lat, 3), 'lon': round(lon, 3)}


def _read(path):
    try:
        with open(path, 'r') as f:
            return json.load(f)
    except Exception:
        return None


def _write(path, data):
    try:
        folder = os.path.dirname(path)
        if folder and not os.path.isdir(folder):
            os.makedirs(folder)
        tmp = path + '.tmp'
        with open(tmp, 'w') as f:
            json.dump(data, f)
        os.replace(tmp, path)
    except Exception:
        pass


def current(lat, lon, cache_path, force=False):
    """الحالة للمدينة: من النسخة المحفوظة لو جديدة، وإلا من الإنترنت.
    لو الإنترنت مقطوع نرجع النسخة المحفوظة ما دامت أحدث من 3 ساعات، وإلا None."""
    now = time.time()
    saved = _read(cache_path)
    same = bool(saved and abs(saved.get('lat', 999) - round(lat, 3)) < 0.01
                and abs(saved.get('lon', 999) - round(lon, 3)) < 0.01)
    if same and not force and now - saved.get('at', 0) < REFRESH:
        return saved
    try:
        data = fetch(lat, lon)
        _write(cache_path, data)
        return data
    except Exception:
        if same and now - saved.get('at', 0) < STALE:
            return saved
        return None
