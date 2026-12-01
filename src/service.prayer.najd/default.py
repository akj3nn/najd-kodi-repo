# -*- coding: utf-8 -*-
"""Najd Prayer entry point: RTL dialog UI, plugin widget, and fallback menu."""
import sys
import urllib.parse
from datetime import datetime

import xbmc
import xbmcaddon
import xbmcgui
import xbmcplugin

from resources.lib.core.prayer_engine import NAMES, name_of
from resources.lib.core import cities, i18n
from resources.lib.gui.window import day_times, next_prayer, ORDER

ADDON = xbmcaddon.Addon()
ADDON_PATH = ADDON.getAddonInfo('path')
HANDLE = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].lstrip('-').isdigit() else -1


def _s(k, d=''):
    v = ADDON.getSetting(k)
    return v if v not in (None, '') else d


def ask_language_once():
    """First visit with "automatic" language and a Kodi language we don't have: ask which one."""
    if i18n.chosen(ADDON) or i18n.kodi_lang() or _s('lang_asked') == 'true':
        return
    ADDON.setSetting('lang_asked', 'true')
    i = xbmcgui.Dialog().select('Language  •  اللغة  •  语言', i18n.picker_labels())
    if i >= 0:
        ADDON.setSetting('ui_lang', str(i + 1))
    i18n.refresh()


def open_ui():
    ask_language_once()
    # Try the rich dialog; fall back to a plain list if the skin engine refuses.
    try:
        from resources.lib.gui.window import open_dialog
        open_dialog(ADDON, ADDON_PATH)
    except Exception as exc:
        xbmc.log('[NajdPrayer] dialog failed, using text fallback: %s' % exc, xbmc.LOGWARNING)
        _text_dashboard()


def _text_dashboard():
    now = datetime.now()
    data = day_times(ADDON, now.date())
    key, dt, _d = next_prayer(ADDON, now)
    if key and dt:
        mins = max(0, int((dt - now).total_seconds() // 60))
        nextline = i18n.tr('next_left', name=name_of(key, dt), hm='%02d:%02d' % (mins // 60, mins % 60))
    else:
        nextline = i18n.tr('no_next')
    body = nextline + '\n\n' + '  |  '.join('%s %s' % (name_of(k, now), data.get(k) or '--:--') for k in ORDER)
    city = cities.name_of(_s('city', '0'), _s('city_name', ''))
    xbmcgui.Dialog().textviewer('%s  |  %s' % (i18n.tr('app'), city), body)


def plugin_widget():
    now = datetime.now()
    data = day_times(ADDON, now.date())
    items = []
    key, dt, _d = next_prayer(ADDON, now)
    if key and dt:
        mins = max(0, int((dt - now).total_seconds() // 60))
        li = xbmcgui.ListItem(label='%s: %s  |  %02d:%02d' % (i18n.tr('next_prayer'), name_of(key, dt),
                                                              mins // 60, mins % 60))
        li.setProperty('prayer_name', name_of(key, dt))
        li.setArt({'icon': ADDON_PATH + '/icon.png'})
        items.append((sys.argv[0] + '?action=open', li, False))
    for k in ORDER:
        li = xbmcgui.ListItem(label='%s  —  %s' % (name_of(k, now), data.get(k) or '--:--'))
        li.setProperty('prayer_name', name_of(k, now))
        li.setProperty('prayer_time', data.get(k) or '')
        items.append((sys.argv[0] + '?action=open', li, False))
    xbmcplugin.addDirectoryItems(HANDLE, items, len(items))
    xbmcplugin.setContent(HANDLE, 'files')
    xbmcplugin.endOfDirectory(HANDLE, cacheToDisc=False)


def screensaver_action(what):
    """From the settings: make this add-on Kodi's screensaver, or preview it now."""
    if what == 'set_screensaver':
        import json
        res = xbmc.executeJSONRPC(json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': 'Settings.SetSettingValue',
                                              'params': {'setting': 'screensaver.mode', 'value': 'service.prayer.najd'}}))
        ok = '"result":true' in res.replace(' ', '')
        xbmcgui.Dialog().notification(i18n.tr('app'), i18n.tr('saver_set') if ok else i18n.tr('saver_set_fail'),
                                      ADDON.getAddonInfo('icon'), 4000)
    elif what in ('preview_screensaver', 'adjust_screensaver'):
        from resources.lib.gui.saver import run
        run(adjust=(what == 'adjust_screensaver'))


def _opened_by_user():
    """True when someone clicked the add-on (its folder is being opened in a media window),
    False when a home-screen widget loads it in the background."""
    return xbmc.getCondVisibility('Window.IsActive(videos) | Window.IsActive(music) | Window.IsActive(programs)'
                                  ' | Window.IsActive(pictures) | Window.IsActive(addonbrowser)'
                                  ' | Window.IsActive(10040)') and not xbmc.getCondVisibility('Window.IsActive(home)')


def main():
    if len(sys.argv) > 1 and sys.argv[1] in ('set_screensaver', 'preview_screensaver', 'adjust_screensaver'):
        screensaver_action(sys.argv[1])
        return
    if HANDLE >= 0 and len(sys.argv) > 2:
        q = urllib.parse.parse_qs(sys.argv[2].lstrip('?'))
        action = q.get('action', [''])[0]
        if action == 'widget' or (not action and not _opened_by_user()):
            plugin_widget()          # a skin widget filling itself in the background
        else:
            # opened from its icon (video / music add-ons, a skin shortcut): no list, straight to the board
            xbmcplugin.endOfDirectory(HANDLE, succeeded=False, updateListing=False, cacheToDisc=False)
            open_ui()
    else:
        open_ui()


if __name__ == '__main__':
    main()
