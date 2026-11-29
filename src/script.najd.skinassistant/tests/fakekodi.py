# -*- coding: utf-8 -*-
"""A small in-process stand-in for Kodi's xbmc / xbmcgui / xbmcvfs / xbmcaddon modules.

    fk = FakeKodi(skin_dir, profile_dir, skin_id)   # installs the fake modules
    fk.addons['plugin.video.x'] = {'enabled': True, 'version': '1.0.0'}
    fk.directories['plugin://plugin.video.x/list'] = ['a', 'b']   # or an exception / 'slow'
"""
import json
import os
import sys
import time
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


class FakeKodi(object):
    def __init__(self, skin_dir, profile_dir, skin_id, logpath=None):
        self.skin_dir = skin_dir
        self.profile_dir = profile_dir
        self.skin_id = skin_id
        self.logpath = logpath or profile_dir
        self.addons = {}
        self.directories = {}
        self.settings = {'debug.showloginfo': False, 'lookandfeel.skinzoom': 0, 'lookandfeel.enablerssfeeds': True,
                         'lookandfeel.skincolors': 'SKINDEFAULT', 'lookandfeel.font': 'Default',
                         'lookandfeel.skintheme': 'SKINDEFAULT'}
        self.skin_bools = set()
        self.skin_strings = {}
        self.props = {}
        self.builtins = []
        self.playing = False
        self.rpc_log = []
        self._install()

    # ---------- json-rpc ----------
    def rpc(self, req):
        r = json.loads(req)
        m, p = r['method'], r.get('params', {})
        self.rpc_log.append(m)

        def ok(res):
            return json.dumps({'id': 1, 'jsonrpc': '2.0', 'result': res})

        def err(msg, code=-32602):
            return json.dumps({'id': 1, 'jsonrpc': '2.0', 'error': {'code': code, 'message': msg}})
        if m == 'Addons.GetAddonDetails':
            a = self.addons.get(p['addonid'])
            if a is None:
                return err('Invalid params.')
            d = {'addonid': p['addonid'], 'name': a.get('name', p['addonid']), 'version': a.get('version', '1.0.0'),
                 'enabled': a.get('enabled', True), 'broken': a.get('broken', False), 'path': ''}
            return ok({'addon': d})
        if m == 'Addons.SetAddonEnabled':
            if p['addonid'] in self.addons:
                self.addons[p['addonid']]['enabled'] = p['enabled']
                return ok('OK')
            return err('Invalid params.')
        if m == 'Addons.GetAddons':
            out = [{'addonid': k, 'name': v.get('name', k), 'thumbnail': 'icon-%s.png' % k, 'fanart': ''}
                   for k, v in self.addons.items() if v.get('plugin') and v.get('enabled', True)]
            return ok({'addons': out, 'limits': {'total': len(out)}})
        if m == 'Settings.GetSettingValue':
            if p['setting'] in self.settings:
                return ok({'value': self.settings[p['setting']]})
            return err('Invalid params.')
        if m == 'Settings.SetSettingValue':
            self.settings[p['setting']] = p['value']
            return ok(True)
        if m == 'Files.GetDirectory':
            d = self.directories.get(p['directory'])
            if d is None:
                return err('Invalid params.', -32602)
            if d == 'slow':
                time.sleep(2)
                return ok({'files': []})
            if isinstance(d, Exception):
                return err(str(d), -32602)
            files = [{'label': x, 'file': x, 'filetype': 'file'} for x in d]
            return ok({'files': files, 'limits': {'start': 0, 'end': len(files), 'total': len(files)}})
        return err('Method not found.', -32601)

    # ---------- infolabels ----------
    def info(self, label):
        if label == 'System.BuildVersion':
            return '21.1 (21.1.0) Git:20240804'
        if label.startswith('Skin.String('):
            return self.skin_strings.get(label[12:-1], '')
        if label.startswith('Window(Home).Property('):
            return self.props.get(label[22:-1], '')
        return ''

    def cond(self, c):
        import re
        c = c.strip()
        if c.startswith('!'):
            return not self.cond(c[1:])
        m = re.match(r'^String\.IsEmpty\(Skin\.String\(([^)]+)\)\)$', c)
        if m:
            return not self.skin_strings.get(m.group(1))
        m = re.match(r'^Skin\.String\(([^,)]+),([^)]*)\)$', c)
        if m:
            return self.skin_strings.get(m.group(1), '') == m.group(2)
        if c.startswith('Skin.HasSetting('):
            return c[16:-1] in self.skin_bools
        if c == 'Player.HasVideo':
            return self.playing
        return False

    def builtin(self, cmd, wait=False):
        self.builtins.append(cmd)
        if cmd.startswith('Skin.SetBool('):
            self.skin_bools.add(cmd[13:-1])
        elif cmd.startswith('Skin.Reset('):
            self.skin_bools.discard(cmd[11:-1])
            self.skin_strings.pop(cmd[11:-1], None)
        elif cmd.startswith('Skin.ToggleSetting('):
            self.skin_bools.symmetric_difference_update({cmd[19:-1]})
        elif cmd.startswith('Skin.SetString('):
            name, _, value = cmd[15:-1].partition(',')
            self.skin_strings[name] = value

    def translate(self, path):
        for pre, real in (('special://skin/', self.skin_dir), ('special://profile/', self.profile_dir),
                          ('special://userdata/', self.profile_dir), ('special://logpath/', self.logpath),
                          ('special://database/', os.path.join(self.profile_dir, 'Database'))):
            if path.startswith(pre):
                return os.path.join(real, path[len(pre):])
        return path

    # ---------- modules ----------
    def _install(self):
        fk = self

        def module(name):
            # reuse an already-imported fake so modules that imported it earlier see the new state
            return sys.modules.get(name) or types.ModuleType(name)
        xbmc = module('xbmc')
        xbmc.LOGDEBUG, xbmc.LOGINFO, xbmc.LOGWARNING, xbmc.LOGERROR = 0, 1, 2, 3
        xbmc.log = lambda msg, level=1: None
        xbmc.executeJSONRPC = fk.rpc
        xbmc.getInfoLabel = fk.info
        xbmc.getCondVisibility = fk.cond
        xbmc.executebuiltin = fk.builtin
        xbmc.getSkinDir = lambda: fk.skin_id
        xbmc.getLocalizedString = lambda n: {342: 'Movies', 20343: 'TV shows', 636: 'Custom'}.get(n, 'L%d' % n)

        class Monitor(object):
            def waitForAbort(self, t=0):
                return False

            def abortRequested(self):
                return False
        xbmc.Monitor = Monitor

        class Player(object):
            def isPlayingVideo(self):
                return fk.playing
        xbmc.Player = Player

        xbmcgui = module('xbmcgui')

        class Window(object):
            def __init__(self, wid=10000):
                pass

            def getProperty(self, k):
                return fk.props.get(k, '')

            def setProperty(self, k, v):
                fk.props[k] = v

            def clearProperty(self, k):
                fk.props.pop(k, None)
        xbmcgui.Window = Window
        xbmcgui.NOTIFICATION_INFO, xbmcgui.NOTIFICATION_WARNING, xbmcgui.NOTIFICATION_ERROR = 'info', 'warning', 'error'

        class ListItem(object):
            def __init__(self, label='', label2=''):
                self.label, self.label2, self.props, self.art = label, label2, {}, {}

            def setProperty(self, k, v):
                self.props[k] = v

            def setLabel2(self, v):
                self.label2 = v

            def setArt(self, art):
                self.art.update(art)

        class ControlList(object):
            def __init__(self):
                self.items, self.pos = [], -1

            def reset(self):
                self.items, self.pos = [], -1

            def addItem(self, li):
                self.items.append(li)
                self.pos = max(self.pos, 0)

            def addItems(self, lis):
                for li in lis:
                    self.addItem(li)

            def selectItem(self, i):
                self.pos = i

            def getSelectedPosition(self):
                return self.pos

        class WindowXMLDialog(object):
            def __init__(self, *args, **kwargs):
                self._props, self._controls, self._focus = {}, {}, None

            def getControl(self, cid):
                return self._controls.setdefault(cid, ControlList())

            def setProperty(self, k, v):
                self._props[k] = v

            def getProperty(self, k):
                return self._props.get(k, '')

            def setFocusId(self, cid):
                self._focus = cid

            def getFocusId(self):
                return self._focus

            def close(self):
                self._closed = True

        class Action(object):
            def __init__(self, aid):
                self.aid = aid

            def getId(self):
                return self.aid

        class Dialog(object):
            def notification(self, *a, **k):
                pass
        xbmcgui.ListItem, xbmcgui.WindowXMLDialog, xbmcgui.Action, xbmcgui.Dialog = ListItem, WindowXMLDialog, Action, Dialog

        xbmcvfs = module('xbmcvfs')
        xbmcvfs.translatePath = fk.translate
        xbmcvfs.exists = lambda p: os.path.exists(fk.translate(p))

        xbmcaddon = module('xbmcaddon')

        class Addon(object):
            def __init__(self, aid=None):
                pass

            def getAddonInfo(self, k):
                return {'profile': fk.profile_dir, 'id': 'script.najd.skinassistant', 'icon': '', 'path': ROOT,
                        'version': '1.0.0'}.get(k, '')

            def getSetting(self, k):
                return ''
        xbmcaddon.Addon = Addon
        for name, mod in (('xbmc', xbmc), ('xbmcgui', xbmcgui), ('xbmcvfs', xbmcvfs), ('xbmcaddon', xbmcaddon)):
            sys.modules[name] = mod


def make_context(fk, settings=None):
    from resources.lib.core.context import Context
    from resources.lib.core.kodi import Kodi
    return Context(Kodi(), os.path.join(fk.profile_dir, 'addon_data', 'script.najd.skinassistant'), settings or {})
