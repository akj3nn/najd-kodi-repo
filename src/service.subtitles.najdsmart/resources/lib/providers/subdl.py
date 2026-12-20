# -*- coding: utf-8 -*-
"""SubDL — https://subdl.com (free API key from your SubDL account)."""
from ..media import is_arabic_code
import re

from ..common import http, setting, log

API = 'https://api.subdl.com/api/v1/subtitles'
DL = 'https://dl.subdl.com'
LANG = {'ar': 'AR', 'en': 'EN', 'fr': 'FR', 'es': 'ES', 'de': 'DE', 'it': 'IT', 'pt': 'PT',
        'tr': 'TR', 'ru': 'RU', 'ja': 'JA', 'ko': 'KO', 'zh': 'ZH'}


def _imdb(x):
    """'tt0151866' from any spelling of an IMDb number ('' if none)."""
    m = re.search(r'(\d{5,9})', str(x or ''))
    return 'tt%07d' % int(m.group(1)) if m else ''


def available():
    return bool(setting('subdl_key')) and setting('use_subdl', 'true') == 'true'


def search(video, langs):
    key = setting('subdl_key')
    params = {
        'api_key': key,
        'languages': ','.join(LANG[l] for l in langs if l in LANG),
        'subs_per_page': 30,
        'releases': 1,
        'comment': 1,                    # the uploader's note (ترجمة أصلية / مسحوبة ...)
    }
    if video['is_episode']:
        params['type'] = 'tv'
        params['season_number'] = video['season']
        params['episode_number'] = video['episode']
        if video.get('show_imdb'):
            params['imdb_id'] = video['show_imdb']
        elif video.get('show_tmdb'):
            params['tmdb_id'] = video['show_tmdb']
        else:
            params['film_name'] = video['tvshow']
    else:
        params['type'] = 'movie'
        if video.get('imdb'):
            params['imdb_id'] = video['imdb']
        elif video.get('tmdb'):
            params['tmdb_id'] = video['tmdb']
        else:
            params['film_name'] = video['title']
            if video.get('year'):
                params['year'] = video['year']
    data = http(API, params=params, timeout=25)
    if not data.get('status') and params.get('imdb_id'):
        # retry with name (some titles miss ids on subdl)
        params.pop('imdb_id', None)
        params['film_name'] = video['tvshow'] if video['is_episode'] else video['title']
        data = http(API, params=params, timeout=25)
    # The IMDb number Kodi gives for what is playing: when SubDL found another
    # title (a search by name), its subtitles are for another work — none are used
    want = _imdb(video.get('show_imdb') if video['is_episode'] else video.get('imdb'))
    if want:
        got = set(_imdb(r.get('imdb_id')) for r in (data.get('results') or []) if isinstance(r, dict))
        got.discard('')
        if got and want not in got:
            log('subdl: found %s, not %s — skipped' % (', '.join(sorted(got)), want))
            return []
    out = []
    for s in data.get('subtitles') or []:
        lang = (s.get('lang') or s.get('language') or '').lower()
        lang = 'ar' if is_arabic_code(lang) else 'en' if lang.startswith('en') else \
            'pt' if lang in ('br_pt', 'pt-br', 'pt_br') else lang
        if lang not in langs:
            continue
        url = s.get('url') or ''
        if not url:
            continue
        out.append({
            'provider': 'subdl',
            'id': url,
            'lang': lang,
            'release': s.get('release_name') or s.get('name') or '',
            'releases': s.get('releases') or [s.get('release_name') or ''],
            'hi': bool(s.get('hi')),
            'hash_match': False,
            'episode': s.get('episode') if not s.get('full_season') else '',
            'author': s.get('author') or '',
            'note': str(s.get('comment') or '')[:400],
        })
    return out


def download(item):
    url = item['id']
    if url.startswith('http'):
        if not url.startswith(DL + '/'):
            raise Exception('رابط تنزيل غير معروف')
    else:
        url = DL + (url if url.startswith('/') else '/' + url)
    return http(url, raw=True, timeout=40, retries=2)
