# -*- coding: utf-8 -*-
"""Ready-made targets for shortcuts and widget sources, built from what is actually installed."""
import os

from resources.lib.core import safeio

SHORTCUTS = (
    ('الأفلام', 'ActivateWindow(Videos,videodb://movies/titles/,return)', ''),
    ('المسلسلات', 'ActivateWindow(Videos,videodb://tvshows/titles/,return)', ''),
    ('الموسيقى', 'ActivateWindow(Music,musicdb://,return)', ''),
    ('البث المباشر', 'ActivateWindow(TVChannels)', ''),
    ('إضافات الفيديو', 'ActivateWindow(Videos,addons://sources/video/,return)', ''),
    ('إضافات البرامج', 'ActivateWindow(Programs,addons://sources/executable/,return)', ''),
    ('المفضلة', 'ActivateWindow(Favourites)', ''),
    ('الطقس', 'ActivateWindow(Weather)', ''),
    ('مدير الملفات', 'ActivateWindow(FileManager)', ''),
    ('الإعدادات', 'ActivateWindow(Settings)', ''),
    ('إحصائيات نجد', 'RunScript(script.najd.stats)', ''),
    ('مواقيت نجد', 'RunScript(service.prayer.najd)', ''),
    ('مساعد سكن نجد', 'RunScript(script.najd.skinassistant)', ''),
)

LIBRARY_WIDGETS = (
    ('أحدث الأفلام المضافة', 'videodb://recentlyaddedmovies/', 'videos'),
    ('أحدث الحلقات المضافة', 'videodb://recentlyaddedepisodes/', 'videos'),
    ('مسلسلات قيد المشاهدة', 'videodb://inprogresstvshows/', 'videos'),
    ('كل الأفلام', 'videodb://movies/titles/', 'videos'),
    ('كل المسلسلات', 'videodb://tvshows/titles/', 'videos'),
    ('المفضلة', 'favourites://', ''),
    ('إحصائيات نجد', 'plugin://script.najd.stats/?action=widget', 'videos'),
)


def skin_playlists(kodi):
    folder = kodi.translate('special://skin/extras/playlists/')
    out = []
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return out
    for f in names:
        if f.endswith('.xsp'):
            out.append(('قائمة السكن: %s' % f[:-4], 'special://skin/extras/playlists/%s' % f, 'videos'))
    return out


def preset_widgets(skin):
    """Widget sources the skin itself ships in its ready-made layouts (known-good paths)."""
    from resources.lib.menus.model import walk
    out, seen = [], set()
    for _title, folder in skin.presets():
        for f in sorted(os.listdir(folder)):
            data, _ = safeio.read_json(os.path.join(folder, f))
            if not isinstance(data, list):
                continue
            whole_file = f.endswith('widgets.json')
            for _loc, it, kind, _d in walk(data):
                if not (kind == 'widgets' or whole_file):
                    continue
                p = it.get('path') or ''
                if p and p not in seen and not p.startswith('special://skin/extras/playlists'):
                    seen.add(p)
                    out.append((it.get('label') or p, p, it.get('target') or 'videos'))
    return out


def widget_sources(kodi, skin, available=None):
    """[(label, path, target)] filtered to sources whose add-on is installed."""
    from resources.lib.widgets.inspector import plugin_id
    out = []
    for label, path, target in list(LIBRARY_WIDGETS) + skin_playlists(kodi) + preset_widgets(skin):
        pid = plugin_id(path)
        if pid and available is not None and not available(pid):
            continue
        out.append((kodi.localize(label), path, target))
    return out


def shortcut_targets(available=None):
    out = []
    for label, path, target in SHORTCUTS:
        if path.startswith('RunScript(') and available is not None:
            aid = path[10:-1].split(',')[0]
            if not available(aid):
                continue
        out.append((label, path, target))
    return out
