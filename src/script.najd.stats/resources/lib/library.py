# -*- coding: utf-8 -*-
"""Reads the video library through Kodi's JSON-RPC."""
import json

import xbmc


def rpc(method, params=None):
    req = {'jsonrpc': '2.0', 'id': 1, 'method': method}
    if params:
        req['params'] = params
    try:
        res = json.loads(xbmc.executeJSONRPC(json.dumps(req)))
    except Exception as exc:
        xbmc.log('[NajdStats] %s failed: %s' % (method, exc), xbmc.LOGWARNING)
        return {}
    if 'error' in res:
        xbmc.log('[NajdStats] %s error: %s' % (method, res['error']), xbmc.LOGWARNING)
        return {}
    return res.get('result') or {}


WATCHED = {'field': 'playcount', 'operator': 'greaterthan', 'value': '0'}


def _total(method, key):
    r = rpc(method, {'limits': {'start': 0, 'end': 1}})
    return int((r.get('limits') or {}).get('total') or 0)


def load():
    """Everything stats.summarize needs. Only watched movies/episodes are fetched (the
    cast lists of a whole library are big); totals come from a cheap count query."""
    movies = rpc('VideoLibrary.GetMovies', {
        'filter': WATCHED,
        'properties': ['title', 'playcount', 'runtime', 'lastplayed', 'cast', 'genre', 'year', 'art'],
    }).get('movies') or []
    episodes = rpc('VideoLibrary.GetEpisodes', {
        'filter': WATCHED,
        'properties': ['title', 'tvshowid', 'showtitle', 'playcount', 'runtime', 'lastplayed',
                       'season', 'episode', 'art'],
    }).get('episodes') or []
    # a show's playcount filter means "every episode watched", so filter on our side
    tvshows = [s for s in (rpc('VideoLibrary.GetTVShows', {
        'properties': ['title', 'cast', 'genre', 'year', 'art', 'episode', 'watchedepisodes'],
    }).get('tvshows') or []) if int(s.get('watchedepisodes') or 0) > 0]
    return {
        'movies': movies, 'episodes': episodes, 'tvshows': tvshows,
        'movies_total': _total('VideoLibrary.GetMovies', 'movies'),
        'episodes_total': _total('VideoLibrary.GetEpisodes', 'episodes'),
    }


def playing_item():
    """What the video player is playing now, as a flat dict for the session log."""
    players = rpc('Player.GetActivePlayers')
    pid = None
    for p in players if isinstance(players, list) else []:
        if p.get('type') == 'video':
            pid = p.get('playerid')
    if pid is None:
        return None
    item = rpc('Player.GetItem', {'playerid': pid, 'properties': [
        'title', 'showtitle', 'season', 'episode', 'year', 'runtime', 'file', 'art']}).get('item') or {}
    art = item.get('art') or {}
    kind = item.get('type') or 'unknown'
    return {
        'mediatype': kind if kind in ('movie', 'episode') else 'other',
        'dbid': int(item.get('id') or 0) if kind in ('movie', 'episode') else 0,
        'title': item.get('title') or item.get('label') or '',
        'showtitle': item.get('showtitle') or '',
        'season': int(item.get('season') or 0) if int(item.get('season') or 0) > 0 else 0,
        'episode': int(item.get('episode') or 0) if int(item.get('episode') or 0) > 0 else 0,
        'year': int(item.get('year') or 0),
        'runtime': int(item.get('runtime') or 0),
        'thumb': art.get('poster') or art.get('tvshow.poster') or art.get('season.poster') or art.get('thumb') or '',
        'file': item.get('file') or '',
    }
