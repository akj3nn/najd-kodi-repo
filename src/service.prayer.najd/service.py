# -*- coding: utf-8 -*-
"""Persistent prayer scheduler + on-video countdown.

The loop wakes every second: the countdown over the video refreshes each second,
while prayer-time checks run every 15 seconds as before.
"""
import time

import xbmc, xbmcaddon, xbmcvfs
from resources.lib.services.scheduler import Scheduler
from resources.lib.gui.osd_countdown import OsdCountdown, HomeBadge

TICK_EVERY = 15  # seconds between prayer-time checks
IDLE_WAIT = 15  # seconds between wake-ups when nothing is shown on screen


class _Monitor(xbmc.Monitor):
    """Kodi tells a running service when its settings were saved; a long-lived
    xbmcaddon.Addon() may keep the old values, so a fresh one is made then."""
    changed = False

    def onSettingsChanged(self):
        self.changed = True
        try:
            from resources.lib.core import i18n
            i18n.refresh()
        except Exception:
            pass


def main():
    addon=xbmcaddon.Addon(); monitor=_Monitor()
    profile=xbmcvfs.translatePath(addon.getAddonInfo('profile'))
    addon_path=addon.getAddonInfo('path')
    scheduler=Scheduler(addon,profile,xbmc,__import__('xbmcgui'),addon_path)
    osd=OsdCountdown(addon_path)
    badge=HomeBadge(addon_path)
    xbmc.log('[NajdPrayer] service started',xbmc.LOGINFO)
    last_tick=0.0; upcoming=None; last_next=0.0
    while not monitor.abortRequested():
        now=time.time()
        if monitor.changed:   # only when the settings were saved
            upcoming=None     # the city or the times may have changed too
            monitor.changed=False
            try:
                addon=xbmcaddon.Addon(); scheduler.addon=addon
            except Exception as exc:
                xbmc.log('[NajdPrayer] settings reload failed: %s'%exc,xbmc.LOGERROR)
        if now-last_tick >= TICK_EVERY:
            last_tick=now
            try: scheduler.tick()
            except Exception as exc: xbmc.log('[NajdPrayer] scheduler failure: %s'%exc,xbmc.LOGERROR)
        try:
            # recompute the next prayer at most every 15 s, or once it has passed
            if upcoming is None or now-last_next >= TICK_EVERY or upcoming[1].timestamp() <= now:
                upcoming=scheduler.next_salah(); last_next=now
        except Exception as exc:
            xbmc.log('[NajdPrayer] next prayer failure: %s'%exc,xbmc.LOGERROR)
        show_osd=addon.getSetting('osd_countdown') != 'false'
        show_badge=addon.getSetting('home_badge') != 'false'
        try:
            osd.update(show_osd, upcoming,
                       int(addon.getSetting('osd_style') or 0) if (addon.getSetting('osd_style') or '0').isdigit() else 0)
            badge.update(show_badge, upcoming)
        except Exception as exc:
            xbmc.log('[NajdPrayer] osd countdown failure: %s'%exc,xbmc.LOGERROR)
        # Wake often only when something is on screen: every 0.25 s with the countdown
        # over a playing video, every second for the home badge, otherwise only for the
        # prayer-time checks (the adhan itself is never late: 15 s is the check period).
        if show_osd and xbmc.Player().isPlayingVideo(): wait=0.25
        elif show_osd or show_badge: wait=1.0
        else: wait=IDLE_WAIT
        if monitor.waitForAbort(wait): break
    osd.detach(); badge.detach()
    xbmc.log('[NajdPrayer] service stopped',xbmc.LOGINFO)

if __name__=='__main__': main()
