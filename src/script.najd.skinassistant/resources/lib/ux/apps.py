# -*- coding: utf-8 -*-
"""«تطبيقاتي»: the apps row of the start page, chosen and ordered by the user.

The row is served by this add-on as a plugin directory (plugin://script.najd.skinassistant/?action=apps),
so any skin widget can show it. Only add-ons that open as a folder (plugin sources) can be listed."""
import json

from resources.lib.core import safeio

RELOAD_PROP = 'NajdApps.Reload'
APPS_PATH = 'plugin://script.najd.skinassistant/?action=apps&reload=$INFO[Window(Home).Property(%s)]' % RELOAD_PROP
FILE = 'apps.json'


def installed(kodi):
    """[(addon_id, name, icon, fanart)] of enabled add-ons that open as a folder, sorted by name."""
    res = kodi.rpc_safe('Addons.GetAddons', {'type': 'xbmc.python.pluginsource', 'enabled': True,
                                             'properties': ['name', 'thumbnail', 'fanart']}, {}) or {}
    out = [(a['addonid'], a.get('name') or a['addonid'], a.get('thumbnail', ''), a.get('fanart', ''))
           for a in res.get('addons', []) if a.get('addonid') != 'script.najd.skinassistant']
    return sorted(out, key=lambda a: a[1].lower())


class Apps(object):
    def __init__(self, ctx):
        self.ctx = ctx
        self.path = ctx.path(FILE)

    def chosen(self):
        data, _ = safeio.read_json(self.path)
        return [a for a in data if isinstance(a, str)] if isinstance(data, list) else []

    def save(self, ids):
        import time
        safeio.atomic_write(self.path, json.dumps(list(ids)), safeio.validate_json_text)
        self.ctx.changes.add('apps', 'تطبيقات الصفحة الرئيسية: %d' % len(ids))
        self.ctx.kodi.set_home_prop(RELOAD_PROP, str(time.time()))     # the row re-reads its list

    def listing(self):
        """What the row shows: the chosen apps in order (only those still installed); every app if none chosen."""
        apps = installed(self.ctx.kodi)
        by_id = dict((a[0], a) for a in apps)
        ids = [i for i in self.chosen() if i in by_id] or [a[0] for a in apps]
        return [by_id[i] for i in ids]


def serve(handle, ctx):
    """Fill a plugin directory with the apps (called from default.py)."""
    import xbmcgui
    import xbmcplugin
    items = []
    for aid, name, icon, fanart in Apps(ctx).listing():
        li = xbmcgui.ListItem(name)
        art = {'icon': icon, 'thumb': icon, 'poster': icon, 'fanart': fanart or icon, 'landscape': fanart or icon}
        li.setArt(art)
        li.setProperty('addonid', aid)
        items.append(('plugin://%s/' % aid, li, True))
    xbmcplugin.addDirectoryItems(handle, items, len(items))
    xbmcplugin.setContent(handle, 'addons')
    xbmcplugin.endOfDirectory(handle, cacheToDisc=False)
