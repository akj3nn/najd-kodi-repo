# -*- coding: utf-8 -*-
"""Kodi dialogs behind one small interface (replaced by a scripted fake in tests)."""
import xbmcgui

HEADING = 'مساعد سكن نجد'


class Dialogs(object):
    def __init__(self, icon=''):
        self.icon = icon

    def select(self, heading, options, preselect=-1):
        """options: list of str or (label, label2[, image]). Returns index or -1."""
        items = []
        for o in options:
            if isinstance(o, (tuple, list)):
                li = xbmcgui.ListItem(o[0], o[1] if len(o) > 1 else '')
                if len(o) > 2 and o[2]:
                    li.setArt({'icon': o[2], 'thumb': o[2]})
                items.append(li)
            else:
                items.append(o)
        detailed = any(isinstance(o, (tuple, list)) for o in options)
        return xbmcgui.Dialog().select(heading or HEADING, items, preselect=preselect, useDetails=detailed)

    def multiselect(self, heading, options):
        """options: list of str or (label, label2[, image]). Returns a list of indexes, or None when cancelled."""
        items = []
        for o in options:
            if isinstance(o, (tuple, list)):
                li = xbmcgui.ListItem(o[0], o[1] if len(o) > 1 else '')
                if len(o) > 2 and o[2]:
                    li.setArt({'icon': o[2], 'thumb': o[2]})
                items.append(li)
            else:
                items.append(o)
        res = xbmcgui.Dialog().multiselect(heading, items, useDetails=True)
        return res or None

    def yesno(self, heading, text, yes='نعم', no='لا'):
        return bool(xbmcgui.Dialog().yesno(heading or HEADING, text, nolabel=no, yeslabel=yes))

    def ok(self, heading, text):
        xbmcgui.Dialog().ok(heading or HEADING, text)

    def text(self, heading, text):
        xbmcgui.Dialog().textviewer(heading or HEADING, text)

    def notify(self, text, ms=3500, error=False):
        xbmcgui.Dialog().notification(HEADING, text, xbmcgui.NOTIFICATION_ERROR if error else self.icon, ms)

    def input(self, heading, default=''):
        """Returns the typed text, or None when cancelled."""
        kb = xbmcgui.Dialog().input(heading, defaultt=default or '')
        return kb or None

    def number(self, heading, default=0):
        v = xbmcgui.Dialog().numeric(0, heading, str(default))
        try:
            return int(v)
        except (TypeError, ValueError):
            return None

    def browse_folder(self, heading):
        """Kodi's directory browser over video sources and add-ons. Returns a path or None."""
        p = xbmcgui.Dialog().browse(0, heading, 'videos', '', False, False, '')
        return p or None

    def progress(self, heading):
        d = xbmcgui.DialogProgress()
        d.create(heading or HEADING, '')
        return d
