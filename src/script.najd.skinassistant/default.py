# -*- coding: utf-8 -*-
"""Najd Skin Assistant.

    RunScript(script.najd.skinassistant)                  open the window
    RunScript(script.najd.skinassistant,section=widgets)  open on a section (dashboard, scan, repair, home,
                                                          widgets, shortcuts, customize, backup, log, settings)
    RunScript(script.najd.skinassistant,quickscan)        quick scan in the background, notify the result
    RunScript(script.najd.skinassistant,rebuild)          regenerate the home screen
    RunScript(script.najd.skinassistant,studio)           «صمم ثيمك»: live theme designer over the home screen
    RunScript(script.najd.skinassistant,section=doctor)   «حل مشكلة الرئيسية» directly
    RunScript(script.najd.skinassistant,theme=najd)       apply a ready theme directly (najd, arab, asia, world,
                                                          series, cinema, family, otaku, offline, simple)
"""
import sys

import xbmcgui


def _args():
    out = {}
    for a in sys.argv[1:]:
        if a.lstrip('-').isdigit() or a.startswith('?'):     # launched as a plugin: ignore handle/query
            continue
        k, _, v = a.partition('=')
        out[k] = v or True
    return out


def quickscan(ctx):
    from resources.lib.diagnostics.checks import QUICK_CHECKS
    from resources.lib.diagnostics.engine import DiagnosticEngine
    from resources.lib.core.issues import CRITICAL, HIGH
    issues = DiagnosticEngine(ctx).run(only=QUICK_CHECKS)
    important = [i for i in issues if i.severity in (CRITICAL, HIGH)]
    msg = ('%d مشكلة مهمة — افتح المساعد للإصلاح' % len(important)) if important else \
        ('لا مشاكل مهمة (%d ملاحظة)' % len(issues) if issues else 'السكن سليم')
    xbmcgui.Dialog().notification('مساعد سكن نجد', msg,
                                  xbmcgui.NOTIFICATION_WARNING if important else xbmcgui.NOTIFICATION_INFO, 5000)


def main():
    from resources.lib.app import make_context
    plugin_args = None
    if len(sys.argv) > 2 and sys.argv[1].isdigit():        # called as a plugin (a skin widget, JSON-RPC)
        import urllib.parse
        query = dict(urllib.parse.parse_qsl(sys.argv[2].lstrip('?')))
        handle = int(sys.argv[1])
        if query.get('action') == 'apps':
            ctx, _addon = make_context()
            from resources.lib.ux.apps import serve
            return serve(handle, ctx)
        import xbmcplugin
        xbmcplugin.endOfDirectory(handle, succeeded=False)
        # the same commands as RunScript: ?theme=najd, ?rebuild=1, ?section=doctor ...
        plugin_args = dict((k, v if v not in ('', '1', 'true') else True) for k, v in query.items())
    args = plugin_args if plugin_args is not None else _args()
    ctx, addon = make_context()
    if 'quickscan' in args:
        return quickscan(ctx)
    if 'rebuild' in args:
        from resources.lib.repair.engine import fix_rebuild_home
        try:
            fix_rebuild_home(ctx)
        except Exception as exc:
            xbmcgui.Dialog().notification('مساعد سكن نجد', str(exc), xbmcgui.NOTIFICATION_ERROR, 5000)
        return
    if isinstance(args.get('theme'), str):
        from resources.lib.ux.sections import THEMES, apply_theme
        tid = args['theme']
        if tid not in [t[0] for t in THEMES]:
            return xbmcgui.Dialog().notification('مساعد سكن نجد', 'ثيم غير معروف: %s' % tid, xbmcgui.NOTIFICATION_ERROR)
        try:
            summary = apply_theme(ctx, tid)
            xbmcgui.Dialog().notification('مساعد سكن نجد', '، '.join(summary[:2]), xbmcgui.NOTIFICATION_INFO, 4000)
        except Exception as exc:
            import traceback
            ctx.kodi.log_error('theme %s failed: %s\n%s' % (tid, exc, traceback.format_exc()))
            xbmcgui.Dialog().notification('مساعد سكن نجد', str(exc), xbmcgui.NOTIFICATION_ERROR, 6000)
        return
    if 'studio' in args:
        from resources.lib.ui.dialogs import Dialogs
        from resources.lib.ui.studio import open_studio
        return open_studio(ctx, addon, Dialogs(addon.getAddonInfo('icon')))
    from resources.lib.ui.window import open_window
    open_window(ctx, addon, args.get('section') if isinstance(args.get('section'), str) else None)


if __name__ == '__main__':
    main()
