# -*- coding: utf-8 -*-
"""The single seam between the add-on and Kodi.

Every other module talks to Kodi only through `Kodi`, so the engines can be tested
against a fake implementation without a running Kodi."""
import json
import os
import re
import threading
import time

import xbmc
import xbmcgui
import xbmcvfs

HOME = 10000
LOG_TAG = '[NajdSkinAssistant]'


class RpcError(Exception):
    def __init__(self, method, error):
        self.method = method
        self.error = error or {}
        Exception.__init__(self, '%s: %s' % (method, self.error.get('message', self.error)))


class Kodi(object):
    """Thin wrapper over xbmc / xbmcgui / xbmcvfs."""

    # ---------- logging ----------
    def log(self, msg, level=None):
        xbmc.log('%s %s' % (LOG_TAG, msg), xbmc.LOGINFO if level is None else level)

    def log_error(self, msg):
        xbmc.log('%s %s' % (LOG_TAG, msg), xbmc.LOGERROR)

    # ---------- json-rpc ----------
    def rpc(self, method, params=None):
        req = {'jsonrpc': '2.0', 'id': 1, 'method': method}
        if params is not None:
            req['params'] = params
        raw = xbmc.executeJSONRPC(json.dumps(req))
        data = json.loads(raw or '{}')
        if 'error' in data:
            raise RpcError(method, data['error'])
        return data.get('result')

    def rpc_safe(self, method, params=None, default=None):
        try:
            return self.rpc(method, params)
        except Exception as exc:
            self.log('rpc %s failed: %s' % (method, exc))
            return default

    def rpc_timeout(self, method, params, timeout):
        """Run a (possibly slow) JSON-RPC call in a worker thread.

        Returns (status, result_or_error, seconds); status is 'ok', 'error' or 'timeout'.
        A timed-out call keeps running in its own thread; Kodi finishes it on its own."""
        box = {}

        def work():
            try:
                box['result'] = self.rpc(method, params)
            except Exception as exc:          # RpcError or a broken response
                box['error'] = exc

        start = time.time()
        t = threading.Thread(target=work)
        t.daemon = True
        t.start()
        t.join(timeout)
        took = time.time() - start
        if t.is_alive():
            return 'timeout', None, took
        if 'error' in box:
            return 'error', box['error'], took
        return 'ok', box.get('result'), took

    # ---------- info labels and builtins ----------
    def info(self, label):
        return xbmc.getInfoLabel(label)

    def cond(self, condition):
        return bool(xbmc.getCondVisibility(condition))

    def builtin(self, command, wait=False):
        self.log('builtin: %s' % command)
        xbmc.executebuiltin(command, wait)

    def localize(self, text):
        """Resolve $LOCALIZE[n] / $ADDON[id n] tokens in a label so the user sees real text."""
        if not text or '$' not in text:
            return text or ''

        def loc(m):
            n = int(m.group(1))
            # skin strings (31000-31999) are not reachable from Python: read them from the skin's own .po
            table = getattr(self, 'skin_strings', None)
            if table is not None and 31000 <= n < 32000 and table.get(n):
                return table.get(n)
            try:
                return xbmc.getLocalizedString(n) or (table.get(n) if table is not None else '') or m.group(0)
            except Exception:
                return m.group(0)
        text = re.sub(r'\$LOCALIZE\[(\d+)\]', loc, text)
        if '$' in text:
            resolved = xbmc.getInfoLabel(text) if text.startswith('$INFO') else ''
            text = resolved or text
        return text

    def skin_id(self):
        return xbmc.getSkinDir()

    def kodi_version(self):
        full = self.info('System.BuildVersion') or ''
        m = re.match(r'(\d+)\.(\d+)', full)
        major = int(m.group(1)) if m else 0
        return {'full': full, 'major': major,
                'name': {19: 'Matrix', 20: 'Nexus', 21: 'Omega', 22: 'Piers'}.get(major, '')}

    def is_playing_video(self):
        return self.cond('Player.HasVideo')

    def wait(self, seconds):
        """Sleep that wakes up when Kodi is closing. Returns True when Kodi asks to abort."""
        return xbmc.Monitor().waitForAbort(seconds)

    # ---------- window properties ----------
    def home_prop(self, key):
        return xbmcgui.Window(HOME).getProperty(key)

    def set_home_prop(self, key, value):
        xbmcgui.Window(HOME).setProperty(key, value)

    def clear_home_prop(self, key):
        xbmcgui.Window(HOME).clearProperty(key)

    # ---------- files ----------
    def translate(self, path):
        return xbmcvfs.translatePath(path)

    def exists(self, path):
        if path.startswith('special://'):
            path = self.translate(path)
        if '://' in path:
            return bool(xbmcvfs.exists(path))
        return os.path.exists(path)

    # ---------- add-ons ----------
    def addon(self, addon_id):
        """Details for an installed add-on, or None when it is not installed."""
        try:
            res = self.rpc('Addons.GetAddonDetails', {
                'addonid': addon_id, 'properties': ['name', 'version', 'enabled', 'broken', 'path']})
        except RpcError:
            return None
        return (res or {}).get('addon')

    def set_addon_enabled(self, addon_id, enabled=True):
        self.rpc('Addons.SetAddonEnabled', {'addonid': addon_id, 'enabled': bool(enabled)})

    # ---------- kodi settings ----------
    def get_setting(self, setting_id):
        res = self.rpc_safe('Settings.GetSettingValue', {'setting': setting_id})
        return None if res is None else res.get('value')

    def set_setting(self, setting_id, value):
        return self.rpc('Settings.SetSettingValue', {'setting': setting_id, 'value': value})
