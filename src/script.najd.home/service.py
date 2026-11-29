# -*- coding: utf-8 -*-
"""Open «واجهة نجد» when Kodi starts (only if enabled in the settings)."""
import xbmc
import xbmcaddon


def main():
    addon = xbmcaddon.Addon()
    if addon.getSetting('open_on_start') != 'true':
        return
    mon = xbmc.Monitor()
    for _ in range(120):                     # wait for the skin's home screen (max 60 s)
        if mon.waitForAbort(0.5):
            return
        if xbmc.getCondVisibility('Window.IsActive(home)') and not xbmc.getCondVisibility('System.HasModalDialog'):
            break
    mon.waitForAbort(1.5)
    xbmc.executebuiltin('RunScript(script.najd.home)')


if __name__ == '__main__':
    main()
