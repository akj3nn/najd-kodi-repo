# -*- coding: utf-8 -*-
"""«واجهة نجد»: RunScript(script.najd.home)   or   RunScript(script.najd.home,tab=movies)"""
import sys

import xbmc
import xbmcaddon
import xbmcvfs


def main():
    import time
    from resources.lib import data as D
    from resources.lib.home import HomeWindow
    addon = xbmcaddon.Addon()
    src = D.Sources(D.Kodi(xbmc), xbmcvfs.translatePath(addon.getAddonInfo('profile')),
                    timeout=int(addon.getSetting('timeout') or 15))
    tab = 0
    for a in sys.argv[1:]:
        keys = [k for k, _t in D.TABS]
        if a.startswith('tab=') and a[4:] in keys:
            tab = keys.index(a[4:])
    state = {'look': int(addon.getSetting('look') or 0)}

    def toggle_look():
        # from whatever is showing now to the other one, kept as a fixed choice
        now = D.is_dark(state['look'], time.localtime().tm_hour)
        state['look'] = 1 if now else 2
        addon.setSetting('look', str(state['look']))

    while True:
        dark = D.is_dark(state['look'], time.localtime().tm_hour)
        w = HomeWindow(D.window_xml(dark), addon.getAddonInfo('path'), 'Default', '1080i', sources=src,
                       rotate=int(addon.getSetting('rotate') or 10), dark=dark, on_look=toggle_look)
        w.tab = tab
        w.doModal()
        again, tab = w.reopen, w.tab
        del w
        if not again:
            break

if __name__ == '__main__':
    main()
