# -*- coding: utf-8 -*-
"""What «واجهة نجد» shows, per tab, from Kodi's library and TMDb Helper (when it is installed).

Everything comes back as plain dicts (no Kodi objects), so it can be tested without Kodi:
    {'label', 'label2', 'art', 'plot', 'genre', 'meta', 'action': (kind, value), 'progress'}
action kinds: 'movieid' / 'episodeid' (play from the library, resuming), 'play' (a playable path),
'folder' (open a directory), 'builtin' (run a Kodi command)."""
import json
import os
import threading
import time

TMDB = 'plugin.video.themoviedb.helper'
PROPS_MOVIE = ['title', 'art', 'genre', 'year', 'runtime', 'plot', 'resume', 'rating', 'file', 'mpaa']
PROPS_EP = ['title', 'art', 'showtitle', 'season', 'episode', 'runtime', 'plot', 'resume', 'file', 'firstaired']

TABS = (('home', 'الرئيسية'), ('movies', 'أفلام'), ('series', 'مسلسلات'), ('apps', 'تطبيقات'),
        ('search', 'بحث'), ('settings', 'إعدادات'))


class Kodi(object):
    """JSON-RPC through xbmc (replaced by a fake in tests)."""

    def __init__(self, xbmc):
        self.xbmc = xbmc

    def rpc(self, method, params=None):
        req = {'jsonrpc': '2.0', 'id': 1, 'method': method}
        if params is not None:
            req['params'] = params
        data = json.loads(self.xbmc.executeJSONRPC(json.dumps(req)) or '{}')
        return data.get('result') if 'error' not in data else None

    def rpc_timeout(self, method, params, timeout):
        box = {}

        def work():
            try:
                box['r'] = self.rpc(method, params)
            except Exception:
                box['r'] = None
        t = threading.Thread(target=work)
        t.daemon = True
        t.start()
        t.join(timeout)
        return box.get('r')

    def addon_enabled(self, aid):
        res = self.rpc('Addons.GetAddonDetails', {'addonid': aid, 'properties': ['enabled']})
        return bool(res and res.get('addon', {}).get('enabled'))


# ---------------------------------------------------------------- item builders
def _hm(minutes):
    minutes = int(minutes or 0)
    if not minutes:
        return ''
    return '%d س %d د' % (minutes // 60, minutes % 60) if minutes >= 60 else '%d د' % minutes


def _progress(resume):
    if resume and resume.get('total'):
        return int(100 * resume.get('position', 0) / resume['total'])
    return 0


def movie_item(m):
    art = m.get('art', {})
    genre = ' / '.join(m.get('genre') or [])[:30]
    meta = ' • '.join(x for x in (str(m.get('year') or ''), genre, _hm((m.get('runtime') or 0) // 60)) if x)
    return {'label': m.get('title') or m.get('label', ''), 'label2': meta, 'meta': meta, 'plot': m.get('plot', ''),
            'genre': (m.get('genre') or [''])[0], 'art': art, 'progress': _progress(m.get('resume')),
            'action': ('movieid', m['movieid']) if m.get('movieid') else ('play', m.get('file', ''))}


def episode_item(e):
    art = dict(e.get('art', {}))
    art.setdefault('fanart', art.get('tvshow.fanart', ''))
    art.setdefault('landscape', art.get('tvshow.landscape', '') or art.get('thumb', ''))
    se = 'م%d ح%d' % (e.get('season', 0), e.get('episode', 0))
    meta = ' • '.join(x for x in (se, e.get('title', ''), _hm((e.get('runtime') or 0) // 60)) if x)
    return {'label': e.get('showtitle') or e.get('title', ''), 'label2': meta, 'meta': meta, 'plot': e.get('plot', ''),
            'genre': '', 'art': art, 'progress': _progress(e.get('resume')),
            'action': ('episodeid', e['episodeid']) if e.get('episodeid') else ('play', e.get('file', ''))}


def file_item(f):
    """An entry of Files.GetDirectory (TMDb Helper lists, smart playlists ...)."""
    art = f.get('art', {}) or {}
    genre = ' / '.join(f.get('genre') or [])[:30] if isinstance(f.get('genre'), list) else (f.get('genre') or '')
    meta = ' • '.join(x for x in (str(f.get('year') or ''), genre, _hm((f.get('runtime') or 0) // 60)) if x and x != '0')
    folder = f.get('filetype') == 'directory'
    return {'label': f.get('title') or f.get('label', ''), 'label2': meta, 'meta': meta, 'plot': f.get('plot', ''),
            'genre': (f.get('genre') or [''])[0] if isinstance(f.get('genre'), list) else genre,
            'art': art, 'progress': 0, 'action': ('folder' if folder else 'play', f.get('file', ''))}


# ---------------------------------------------------------------- sources
class Sources(object):
    def __init__(self, kodi, profile='', timeout=15, limit=20):
        self.k = kodi
        self.profile = profile
        self.timeout = timeout
        self.limit = limit
        self._tmdb = None

    @property
    def tmdb(self):
        if self._tmdb is None:
            self._tmdb = self.k.addon_enabled(TMDB)
        return self._tmdb

    def movies(self, filt=None, sort=None):
        p = {'properties': PROPS_MOVIE, 'limits': {'start': 0, 'end': self.limit}}
        if filt:
            p['filter'] = filt
        if sort:
            p['sort'] = sort
        res = self.k.rpc('VideoLibrary.GetMovies', p) or {}
        return [movie_item(m) for m in res.get('movies', [])]

    def episodes(self, filt=None, sort=None):
        p = {'properties': PROPS_EP, 'limits': {'start': 0, 'end': self.limit}}
        if filt:
            p['filter'] = filt
        if sort:
            p['sort'] = sort
        res = self.k.rpc('VideoLibrary.GetEpisodes', p) or {}
        return [episode_item(e) for e in res.get('episodes', [])]

    def in_progress(self):
        f = {'field': 'inprogress', 'operator': 'true', 'value': ''}
        s = {'method': 'lastplayed', 'order': 'descending'}
        items = self.episodes(f, s) + self.movies(f, s)
        return items[:self.limit]

    def watched_movies(self):
        return self.movies({'field': 'playcount', 'operator': 'greaterthan', 'value': '0'},
                           {'method': 'lastplayed', 'order': 'descending'})

    def watched_episodes(self):
        return self.episodes({'field': 'playcount', 'operator': 'greaterthan', 'value': '0'},
                             {'method': 'lastplayed', 'order': 'descending'})

    def recent_movies(self):
        return self.movies(sort={'method': 'dateadded', 'order': 'descending'})

    def recent_episodes(self):
        return self.episodes(sort={'method': 'dateadded', 'order': 'descending'})

    def directory(self, path):
        res = self.k.rpc_timeout('Files.GetDirectory', {
            'directory': path, 'media': 'files', 'limits': {'start': 0, 'end': self.limit},
            'properties': ['title', 'art', 'genre', 'year', 'runtime', 'plot', 'file']}, self.timeout) or {}
        return [file_item(f) for f in res.get('files', []) if f.get('label') not in ('..', '')]

    def tmdb_list(self, info, kind, extra=''):
        if not self.tmdb:
            return []
        return self.directory('plugin://%s/?info=%s&tmdb_type=%s%s' % (TMDB, info, kind, extra))

    def month(self, kind, best=False):
        if kind == 'movie':
            q = '&sort_by=%s&primary_release_date.gte=t-45&primary_release_date.lte=t-0&vote_count.gte=30&with_id=True'
        else:
            q = '&sort_by=%s&air_date.gte=t-30&air_date.lte=t-0&vote_count.gte=20&with_id=True'
        return self.tmdb_list('discover', kind, q % ('vote_average.desc' if best else 'popularity.desc'))

    def search(self, text):
        q = text.replace('"', '')
        f = {'field': 'title', 'operator': 'contains', 'value': q}
        local = self.movies(f) + [dict(it, label=it['label']) for it in self.shows(q)]
        online = self.tmdb_list('search', 'movie', '&query=%s' % q) + self.tmdb_list('search', 'tv', '&query=%s' % q)
        return local, online

    def shows(self, text):
        res = self.k.rpc('VideoLibrary.GetTVShows', {'properties': ['title', 'art', 'year', 'plot', 'genre', 'file'],
                                                     'filter': {'field': 'title', 'operator': 'contains', 'value': text},
                                                     'limits': {'start': 0, 'end': self.limit}}) or {}
        out = []
        for s in res.get('tvshows', []):
            it = file_item(dict(s, filetype='directory', file='videodb://tvshows/titles/%d/' % s['tvshowid']))
            out.append(it)
        return out

    # ------------------------------------------------------------ apps
    def installed_apps(self):
        res = self.k.rpc('Addons.GetAddons', {'type': 'xbmc.python.pluginsource', 'enabled': True,
                                              'properties': ['name', 'thumbnail', 'fanart']}) or {}
        # real apps only: video/program plugins and the Najd apps; helper modules of skins are left out
        keep = lambda aid: aid.startswith('plugin.') or aid in ('script.najd.stats', 'service.prayer.najd')
        return sorted([a for a in res.get('addons', []) if keep(a['addonid'])],
                      key=lambda a: (a.get('name') or a['addonid']).lower())

    def apps(self, chosen=None, builtins=False):
        """Tiles for the chosen app ids, in their order (all installed apps when nothing is chosen)."""
        apps = self.installed_apps()
        by_id = dict((a['addonid'], a) for a in apps)
        known = lambda i: i in by_id or i in BUILTIN_APPS
        ids = [i for i in (chosen or []) if known(i)] or [a['addonid'] for a in apps]
        out = [app_tile(i, by_id.get(i)) for i in ids]
        if builtins:
            out += [app_tile(i) for i in BUILTIN_ORDER if i not in ids]
        return out

    def _apps_file(self):
        return os.path.join(self.profile, 'apps.json')

    def chosen_apps(self):
        """The apps of the «تطبيقاتي» row: this add-on's own list, else the one picked in «مساعد سكن نجد»."""
        for p in (self._apps_file(), os.path.join(self.profile, '..', 'script.najd.skinassistant', 'apps.json')):
            try:
                with open(p) as f:
                    data = json.load(f)
                return [a for a in data if isinstance(a, str)]
            except (IOError, OSError, ValueError):
                continue
        return []

    def save_apps(self, ids):
        if not os.path.isdir(self.profile):
            os.makedirs(self.profile)
        tmp = self._apps_file() + '.tmp'
        with open(tmp, 'w') as f:
            json.dump(list(ids), f)
        os.replace(tmp, self._apps_file())

    def my_app_ids(self):
        """The ids actually shown in «تطبيقاتي» right now."""
        return [t['id'] for t in self.apps(self.chosen_apps())]


# library shortcuts that can sit in the apps row like any app
BUILTIN_APPS = {
    'najd:movies': ('مكتبة الأفلام', 'g_film', 'ActivateWindow(Videos,videodb://movies/titles/,return)'),
    'najd:tvshows': ('مكتبة المسلسلات', 'g_tv', 'ActivateWindow(Videos,videodb://tvshows/titles/,return)'),
    'najd:favourites': ('المفضلة', 'g_star', 'ActivateWindow(FavouritesBrowser)'),
}
BUILTIN_ORDER = ('najd:movies', 'najd:tvshows', 'najd:favourites')
ADD_TILE = {'id': '', 'label': 'إضافة', 'label2': '', 'art': {'icon': 'g_plus'}, 'action': ('add', ''),
            'plot': '', 'genre': '', 'meta': '', 'progress': 0}


def app_tile(aid, addon=None):
    if aid in BUILTIN_APPS:
        name, icon, cmd = BUILTIN_APPS[aid]
        return {'id': aid, 'label': name, 'label2': '', 'art': {'icon': icon}, 'action': ('builtin', cmd),
                'plot': '', 'genre': '', 'meta': '', 'progress': 0}
    addon = addon or {}
    return {'id': aid, 'label': addon.get('name') or aid, 'label2': '',
            'art': {'icon': addon.get('thumbnail', ''), 'fanart': addon.get('fanart', '')},
            'action': ('folder', 'plugin://%s/' % aid), 'plot': '', 'genre': '', 'meta': '', 'progress': 0}


def move(ids, aid, step):
    """ids with aid moved step places (clamped)."""
    ids = list(ids)
    if aid not in ids:
        return ids
    i = ids.index(aid)
    j = max(0, min(len(ids) - 1, i + step))
    ids.insert(j, ids.pop(i))
    return ids


SETTINGS = (
    ('الحساب', 'g_user', 'account'),
    ('نهاري ومسائي', 'g_moon', 'look'),
    ('كودي', 'g_gear', 'ActivateWindow(Settings)'),
    ('السكن', 'g_gear', 'ActivateWindow(SkinSettings)'),
    ('مساعد نجد', 'g_apps', 'RunScript(script.najd.skinassistant)'),
    ('رئيسية السكن', 'g_apps', 'close'),
)


def page(src, tab):
    """{'apps_title', 'apps', 'hero', 'rows': [(title, items)], 'empty'} for a tab."""
    out = {'apps_title': '', 'apps': [], 'hero': [], 'rows': [], 'empty': ''}
    if tab == 'home':
        out['apps_title'] = 'تطبيقاتي'
        out['apps'] = src.apps(src.chosen_apps()) + [dict(ADD_TILE)]
        trending = src.tmdb_list('trending_week', 'movie') + src.tmdb_list('trending_week', 'tv')
        new = src.recent_movies() + src.recent_episodes()
        out['hero'] = [i for i in trending + new if i['art'].get('fanart')][:5]
        out['rows'] = [('أكمل المشاهدة', src.in_progress()),
                       ('الرائج الآن', trending[:src.limit]),
                       ('جديد', (src.tmdb_list('now_playing', 'movie') or new)[:src.limit])]
    elif tab in ('movies', 'series'):
        kind = 'movie' if tab == 'movies' else 'tv'
        week = src.tmdb_list('trending_week', kind)
        mine = src.recent_movies() if tab == 'movies' else src.recent_episodes()
        out['hero'] = [i for i in week + mine if i['art'].get('fanart')][:5]
        if tab == 'movies':
            out['rows'] = [('سجل الأفلام', src.watched_movies()), ('الأفضل هذا الأسبوع', week),
                           ('الأفضل هذا الشهر', src.month('movie', best=True))]
        else:
            out['rows'] = [('سجل المسلسلات', src.watched_episodes()), ('الأشهر هذا الأسبوع', week),
                           ('الأشهر هذا الشهر', src.month('tv'))]
    elif tab == 'apps':
        out['apps_title'] = 'كل التطبيقات'
        out['apps'] = src.apps(builtins=True)
    elif tab == 'settings':
        out['apps_title'] = 'الإعدادات'
        out['apps'] = [{'id': '', 'label': l, 'label2': '', 'art': {'icon': icon}, 'action': ('builtin', cmd), 'plot': '',
                        'genre': '', 'meta': '', 'progress': 0} for l, icon, cmd in SETTINGS]
    elif tab == 'search':
        out['empty'] = 'اضغط «موافق» على تبويب «بحث» واكتب ما تبحث عنه'
    if not [a for a in out['apps'] if a['action'][0] != 'add'] and not out['hero'] and not any(items for _t, items in out['rows']) and not out['empty']:
        out['empty'] = 'لا يوجد محتوى بعد: أضف أفلاماً لمكتبتك أو ثبّت TMDb Helper.'
    return out


def search_page(src, text):
    local, online = src.search(text)
    out = {'apps_title': '', 'apps': [], 'hero': [i for i in local + online if i['art'].get('fanart')][:3],
           'rows': [('من مكتبتي: %s' % text, local), ('من الإنترنت', online)], 'empty': ''}
    if not local and not online:
        out['empty'] = 'لا نتائج لـ «%s»' % text
    return out


def is_dark(look, hour):
    """look: 0 = automatic (evening look from 18:00 to 06:00), 1 = day, 2 = evening."""
    return look == 2 or (look == 0 and (hour >= 18 or hour < 6))


def window_xml(dark):
    return 'najd-home-dark.xml' if dark else 'najd-home.xml'


def stamp():
    return time.strftime('%H:%M')
