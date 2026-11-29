# -*- coding: utf-8 -*-
"""«واجهة نجد»: RunScript(script.najd.home)   or   RunScript(script.najd.home,tab=movies)"""
import sys

import xbmc
import xbmcaddon
import xbmcvfs


def main():
    from resources.lib import data as D
    from resources.lib.home import HomeWindow
    addon = xbmcaddon.Addon()
    src = D.Sources(D.Kodi(xbmc), xbmcvfs.translatePath(addon.getAddonInfo('profile')),
                    timeout=int(addon.getSetting('timeout') or 15))
    w = HomeWindow('najd-home.xml', addon.getAddonInfo('path'), 'Default', '1080i', sources=src,
                   rotate=int(addon.getSetting('rotate') or 10))
    for a in sys.argv[1:]:
        if a.startswith('tab='):
            keys = [k for k, _t in D.TABS]
            if a[4:] in keys:
                w.tab = keys.index(a[4:])
    w.doModal()
    del w


if __name__ == '__main__':
    main()
