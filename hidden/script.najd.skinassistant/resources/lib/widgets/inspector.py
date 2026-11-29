# -*- coding: utf-8 -*-
"""Find every widget in the skin's menus and test what it really returns.

Status values
    ok        returned items
    empty     the source answered but has nothing right now (NOT treated as broken)
    timeout   no answer within the time limit (slow, not necessarily broken)
    error     the source answered with an error
    addon_missing / addon_disabled / file_missing / no_path   static problems found before running
    dynamic   the path depends on skin variables and cannot be tested from Python
    untested  never tested yet
"""
import json
import os
import re
import time

from resources.lib.core import safeio
from resources.lib.menus.model import Menu, is_disabled

STATUS_LABEL = {
    'ok': 'يعمل', 'empty': 'فارغ حالياً', 'timeout': 'بطيء / لم يستجب', 'error': 'خطأ',
    'addon_missing': 'الإضافة غير مثبتة', 'addon_disabled': 'الإضافة معطلة', 'file_missing': 'الملف غير موجود',
    'no_path': 'بلا مسار', 'dynamic': 'مسار ديناميكي', 'untested': 'لم يُختبر', 'hidden': 'مخفي',
}
STATUS_COLOR = {
    'ok': 'FF5CCB8A', 'empty': 'FF8CA9B8', 'timeout': 'FFE9B949', 'error': 'FFE5484D', 'addon_missing': 'FFE5484D',
    'addon_disabled': 'FFF08A3C', 'file_missing': 'FFE5484D', 'no_path': 'FFF08A3C', 'dynamic': 'FF8CA9B8',
    'untested': 'FF8CA9B8', 'hidden': 'FF6B7A90',
}
BROKEN = ('error', 'addon_missing', 'addon_disabled', 'file_missing', 'no_path')

_ACTIVATE = re.compile(r'^\s*ActivateWindow\s*\(\s*[^,()]+\s*,\s*"?([^,"()]+)"?', re.I)


def plugin_id(path):
    m = re.match(r'^plugin://([^/?]+)', path or '')
    return m.group(1) if m else None


def source_of(path):
    """Human label for where a widget's content comes from."""
    pid = plugin_id(path)
    if pid:
        return pid
    p = (path or '').lower()
    for pre, name in (('special://skin/extras/playlists', 'قوائم السكن الذكية'), ('special://', 'ملف محلي'),
                      ('library://', 'مكتبة كودي'), ('videodb://', 'مكتبة الفيديو'), ('musicdb://', 'مكتبة الموسيقى'),
                      ('pvr://', 'البث المباشر PVR'), ('addons://', 'الإضافات'), ('favourites://', 'المفضلة'),
                      ('sources://', 'المصادر')):
        if p.startswith(pre):
            return name
    return 'غير معروف' if path else '—'


class Widget(object):
    def __init__(self, ref, loc, item, parent):
        self.ref = ref
        self.loc = loc
        self.item = item
        self.parent = parent

    @property
    def raw_path(self):
        return self.item.get('path', '') or ''

    @property
    def path(self):
        """The directory to test: unwraps ActivateWindow(window,path) and XML-escaped ampersands."""
        p = self.raw_path.replace('&amp;', '&').strip()
        m = _ACTIVATE.match(p)
        return m.group(1).strip() if m else p

    @property
    def disabled(self):
        return is_disabled(self.item) or bool(self.parent and is_disabled(self.parent))

    @property
    def key(self):
        return '%s|%s' % (self.ref.name, self.item.get('guid') or '/'.join(str(x) for x in self.loc))


def collect(skin):
    """Every widget in every menu of the skin, as Widget objects."""
    out = []
    for ref in skin.menus():
        menu = Menu(ref)
        for loc, it, parent in menu.widgets():
            out.append(Widget(ref, loc, it, parent))
    return out


class ResultStore(object):
    """Last test result per widget path, kept between runs (results.json in the profile)."""

    def __init__(self, path):
        self.path = path
        data, _ = safeio.read_json(path)
        self.data = data if isinstance(data, dict) else {}

    def get(self, path):
        return self.data.get(path)

    def put(self, path, result):
        self.data[path] = result

    def save(self):
        try:
            safeio.atomic_write(self.path, json.dumps(self.data, ensure_ascii=False), safeio.validate_json_text)
        except Exception:
            pass


class Inspector(object):
    def __init__(self, ctx):
        self.ctx = ctx
        self.kodi = ctx.kodi
        self.results = ResultStore(ctx.path('widget_results.json'))
        self._addons = {}

    def addon_state(self, addon_id):
        if addon_id not in self._addons:
            a = self.kodi.addon(addon_id)
            self._addons[addon_id] = 'missing' if not a else ('enabled' if a.get('enabled') else 'disabled')
        return self._addons[addon_id]

    def resolve(self, path):
        """Fill $INFO[..] / $LOCALIZE[..] the way the skin would. Returns (path, dynamic)."""
        dynamic = '$VAR[' in path or '$PARAM[' in path or '$ESCINFO[' in path or '{' in path

        def info(m):
            inner = m.group(1).split(',')[0]
            return self.kodi.info(inner) or ''
        path = re.sub(r'\$INFO\[([^\]]+)\]', info, path)
        path = self.kodi.localize(path)
        return path, dynamic

    def static_check(self, w):
        """Problems that are visible without running the widget."""
        path = w.path
        if not path:
            return 'no_path', 'لا يوجد مسار لهذا الودجت'
        pid = plugin_id(path)
        if pid:
            state = self.addon_state(pid)
            if state == 'missing':
                return 'addon_missing', 'الإضافة %s غير مثبتة' % pid
            if state == 'disabled':
                return 'addon_disabled', 'الإضافة %s معطلة' % pid
        if path.startswith('special://') and '$' not in path:
            real = self.kodi.translate(path.split('?')[0])
            if not os.path.exists(real):
                return 'file_missing', 'الملف غير موجود: %s' % path
            if real.endswith('.xsp'):
                err = safeio.check_xml(real)
                if err:
                    return 'error', 'قائمة ذكية تالفة (%s)' % err
        return None, ''

    def test(self, w, timeout=None, limit=None):
        timeout = float(timeout or self.ctx.setting('widget_timeout', 20))
        limit = int(limit or 200)
        status, msg = self.static_check(w)
        result = {'time': time.time(), 'count': None, 'took': 0.0, 'error': msg}
        if status:
            result['status'] = status
            return self._keep(w, result)
        path, dynamic = self.resolve(w.path)
        if dynamic:
            result.update(status='dynamic', error='المسار يعتمد على متغيرات السكن ولا يمكن اختباره خارجه')
            return self._keep(w, result)
        params = {'directory': path, 'media': 'files', 'properties': ['title', 'file'],
                  'limits': {'start': 0, 'end': limit}}
        st, res, took = self.kodi.rpc_timeout('Files.GetDirectory', params, timeout)
        if st == 'error' and 'nvalid param' in str(res):      # very old JSON-RPC without limits
            params.pop('limits')
            st, res, took = self.kodi.rpc_timeout('Files.GetDirectory', params, timeout)
        result['took'] = round(took, 2)
        if st == 'timeout':
            result.update(status='timeout', error='لم يستجب خلال %d ثانية' % timeout)
        elif st == 'error':
            result.update(status='error', error=str(res))
        else:
            files = (res or {}).get('files') or []
            total = ((res or {}).get('limits') or {}).get('total')
            count = total if isinstance(total, int) and total >= len(files) else len(files)
            result.update(status='ok' if files else 'empty', count=count, error='')
        return self._keep(w, result)

    def _keep(self, w, result):
        self.results.put(w.path, result)
        return result

    def last(self, w):
        if w.disabled:
            return {'status': 'hidden', 'count': None, 'error': '', 'time': None}
        return self.results.get(w.path) or {'status': 'untested', 'count': None, 'error': '', 'time': None}

    def test_all(self, widgets, progress=None, include_hidden=False):
        """Test widgets one by one. Skips paths already tested in this run and stops when video starts."""
        done = {}
        todo = [w for w in widgets if include_hidden or not w.disabled]
        for n, w in enumerate(todo):
            if progress and progress(n, len(todo), w):
                break
            if self.kodi.is_playing_video() and self.ctx.setting('pause_during_playback', 'true') == 'true':
                break
            if w.path in done:
                continue
            done[w.path] = self.test(w)
        self.results.save()
        return done
