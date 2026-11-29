# -*- coding: utf-8 -*-
"""Optional light background check (off by default).

Sleeps almost all the time. When enabled it runs only the quick read-only checks, never while a
video plays, never while the user is actively navigating, and at most every N hours. It does not
run widgets, does not read the full skin XML and does not change anything unless the user enabled
"rebuild the home screen automatically when its generated file is missing"."""
import time

import xbmc
import xbmcaddon
import xbmcgui

from resources.lib.core.context import ADDON_ID

FIRST_DELAY = 180         # seconds after Kodi starts
IDLE_SECONDS = 60


def _settings():
    a = xbmcaddon.Addon(ADDON_ID)
    return a, a.getSetting('scheduled_scan') == 'true', max(1, int(a.getSetting('scan_interval_hours') or 12))


def run_check():
    from resources.lib.app import make_context
    from resources.lib.core.issues import CRITICAL, HIGH
    from resources.lib.diagnostics.checks import QUICK_CHECKS
    from resources.lib.diagnostics.engine import DiagnosticEngine
    ctx, addon = make_context()
    before = DiagnosticEngine(ctx).last()
    known = set(i.key for i in (before['issues'] if before else []))
    issues = DiagnosticEngine(ctx).run(only=QUICK_CHECKS)
    important = [i for i in issues if i.severity in (CRITICAL, HIGH)]
    if addon.getSetting('auto_rebuild_missing') == 'true' and any(i.code == 'gen_missing' for i in issues):
        from resources.lib.repair.engine import fix_rebuild_home
        try:
            fix_rebuild_home(ctx)
            return
        except Exception as exc:
            ctx.kodi.log_error('auto rebuild failed: %s' % exc)
    new = [i for i in important if i.key not in known]
    if new and addon.getSetting('notify_on_issues') != 'false':
        xbmcgui.Dialog().notification('مساعد سكن نجد', '%s — افتح المساعد للإصلاح' % new[0].title,
                                      xbmcgui.NOTIFICATION_WARNING, 7000)


def main():
    monitor = xbmc.Monitor()
    if monitor.waitForAbort(FIRST_DELAY):
        return
    last = 0.0
    while not monitor.abortRequested():
        try:
            _addon, enabled, hours = _settings()
        except Exception:
            enabled, hours = False, 12
        due = time.time() - last >= hours * 3600
        idle = xbmc.getCondVisibility('System.IdleTime(%d)' % IDLE_SECONDS)
        if enabled and due and idle and not xbmc.getCondVisibility('Player.HasVideo'):
            try:
                run_check()
            except Exception as exc:
                xbmc.log('[NajdSkinAssistant] scheduled check failed: %s' % exc, xbmc.LOGERROR)
            last = time.time()
        if monitor.waitForAbort(300):
            break


if __name__ == '__main__':
    main()
