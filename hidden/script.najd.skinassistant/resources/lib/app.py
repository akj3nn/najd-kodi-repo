# -*- coding: utf-8 -*-
"""Builds the Context from the add-on's settings (shared by default.py and service.py)."""
import xbmcaddon
import xbmcvfs

from resources.lib.core.context import ADDON_ID, Context
from resources.lib.core.kodi import Kodi

SETTING_KEYS = ('widget_timeout', 'backup_keep', 'pause_during_playback', 'scheduled_scan', 'scan_interval_hours',
                'notify_on_issues', 'widgets_per_page_warn', 'auto_rebuild_missing')


def make_context(addon=None):
    addon = addon or xbmcaddon.Addon(ADDON_ID)
    settings = {}
    for k in SETTING_KEYS:
        try:
            settings[k] = addon.getSetting(k)
        except Exception:
            settings[k] = ''
    return Context(Kodi(), xbmcvfs.translatePath(addon.getAddonInfo('profile')), settings), addon
