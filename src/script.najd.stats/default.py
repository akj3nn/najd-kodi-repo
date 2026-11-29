# -*- coding: utf-8 -*-
"""Najd Stats entry point: the stats window, a home-screen widget, and settings actions."""
import sys
import urllib.parse

import xbmc
import xbmcaddon
import xbmcgui
import xbmcplugin
import xbmcvfs

ADDON = xbmcaddon.Addon()
HANDLE = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].lstrip('-').isdigit() else -1


def open_ui():
    from resources.lib.gui import open_window
    open_window(ADDON)


def clear_log():
    if xbmcgui.Dialog().yesno('إحصائيات نجد', 'حذف سجل المشاهدة الذي سجّلته الإضافة؟[CR]'
                              'لن تتأثر حالة «تمت المشاهدة» في مكتبة كودي.'):
        from resources.lib.db import Store
        Store(xbmcvfs.translatePath(ADDON.getAddonInfo('profile'))).clear()
        xbmcgui.Dialog().notification('إحصائيات نجد', 'حُذف السجل', ADDON.getAddonInfo('icon'), 3000)


def widget():
    """plugin://script.najd.stats/?action=widget : a few headline numbers for a skin widget."""
    from datetime import date
    from resources.lib import stats as S
    from resources.lib.db import Store
    from resources.lib.library import load
    lib = load()
    sessions = Store(xbmcvfs.translatePath(ADDON.getAddonInfo('profile'))).sessions(
        int(ADDON.getSetting('min_watch_sec') or 60))
    s = S.summarize(lib['movies'], lib['episodes'], lib['tvshows'], sessions, date.today(),
                    lib['movies_total'], lib['episodes_total'])
    icon = ADDON.getAddonInfo('icon')
    rows = [
        ('الأفلام المشاهدة', '{:,}'.format(s['movies_watched'])),
        ('ساعات المشاهدة', S.fmt_hours(s['hours_total'])),
        ('الحلقات', '{:,}'.format(s['episodes_watched'])),
        ('السلسلة الحالية', S.days_word(s['streak']['current']) if s['streak']['current'] else '0'),
        ('هذا الأسبوع', '%s ساعة' % S.fmt_hours(s['hours_week'])),
    ]
    if s['actors']:
        rows.append(('أكثر ممثل', s['actors'][0]['name']))
    items = []
    for k, v in rows:
        li = xbmcgui.ListItem(label='%s: %s' % (k, v), label2=v)
        li.setProperty('stat_name', k)
        li.setProperty('stat_value', v)
        li.setArt({'icon': icon, 'thumb': icon})
        items.append(('plugin://script.najd.stats/?action=open', li, False))
    xbmcplugin.addDirectoryItems(HANDLE, items, len(items))
    xbmcplugin.setContent(HANDLE, 'files')
    xbmcplugin.endOfDirectory(HANDLE, cacheToDisc=False)


def _opened_by_user():
    return xbmc.getCondVisibility('Window.IsActive(videos) | Window.IsActive(programs)'
                                  ' | Window.IsActive(addonbrowser) | Window.IsActive(10040)') \
        and not xbmc.getCondVisibility('Window.IsActive(home)')


def main():
    if len(sys.argv) > 1 and sys.argv[1] == 'clear_log':
        clear_log()
        return
    if HANDLE >= 0 and len(sys.argv) > 2:
        q = urllib.parse.parse_qs(sys.argv[2].lstrip('?'))
        action = q.get('action', [''])[0]
        if action == 'widget' or (not action and not _opened_by_user()):
            widget()
        else:
            xbmcplugin.endOfDirectory(HANDLE, succeeded=False, updateListing=False, cacheToDisc=False)
            open_ui()
    else:
        open_ui()


if __name__ == '__main__':
    main()
