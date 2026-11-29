# -*- coding: utf-8 -*-
"""Pure statistics: no Kodi imports, so it can be tested anywhere.

Inputs are the plain dicts Kodi's JSON-RPC returns (movies, episodes, tv shows) plus the
playback sessions the service logged. Two sources describe the same viewing, so they are
merged without counting anything twice:

* totals (titles watched, hours) come from the library: playcount x runtime, which also
  covers everything watched before this add-on was installed;
* the history, the calendar (streaks, best day, monthly chart) uses the logged sessions
  where they exist, and falls back to the library's "last played" date for items that were
  never logged.
"""
from collections import Counter, defaultdict
from datetime import datetime, timedelta, date

CAST_DEPTH = 15          # only the top-billed actors of a title count for "most watched actors"

GREG_MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو',
               'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر']
SHORT_MONTHS = ['ينا', 'فبر', 'مار', 'أبر', 'ماي', 'يون', 'يول', 'أغس', 'سبت', 'أكت', 'نوف', 'ديس']
WEEKDAYS = ['الإثنين', 'الثلاثاء', 'الأربعاء', 'الخميس', 'الجمعة', 'السبت', 'الأحد']


def parse_dt(text):
    """Kodi's 'YYYY-MM-DD HH:MM:SS' (or empty) -> datetime or None."""
    if not text:
        return None
    for fmt in ('%Y-%m-%d %H:%M:%S', '%Y-%m-%d'):
        try:
            return datetime.strptime(text[:19], fmt)
        except ValueError:
            pass
    return None


def _int(v):
    try:
        return int(v or 0)
    except (TypeError, ValueError):
        return 0


def _thumb(art, *keys):
    art = art or {}
    for k in keys:
        if art.get(k):
            return art[k]
    return ''


def history(movies, episodes, sessions):
    """One entry per viewing, newest first. Logged sessions win; library 'last played'
    fills in for what was watched before logging began (or on another device)."""
    logged = set()
    out = []
    for s in sessions:
        kind = s.get('mediatype') or 'other'
        dbid = _int(s.get('dbid'))
        if dbid > 0 and kind in ('movie', 'episode'):
            logged.add((kind, dbid))
        start = datetime.fromtimestamp(float(s['start']))
        out.append({
            'when': start, 'kind': kind, 'dbid': dbid,
            'title': s.get('title') or '',
            'showtitle': s.get('showtitle') or '',
            'season': _int(s.get('season')), 'episode': _int(s.get('episode')),
            'year': _int(s.get('year')),
            'seconds': float(s.get('seconds') or 0),
            'finished': bool(s.get('finished')),
            'thumb': s.get('thumb') or '',
            'logged': True,
        })
    for m in movies:
        when = parse_dt(m.get('lastplayed'))
        if when is None or _int(m.get('playcount')) <= 0 or ('movie', _int(m.get('movieid'))) in logged:
            continue
        out.append({'when': when, 'kind': 'movie', 'dbid': _int(m.get('movieid')),
                    'title': m.get('title') or '', 'showtitle': '', 'season': 0, 'episode': 0,
                    'year': _int(m.get('year')), 'seconds': float(_int(m.get('runtime'))),
                    'finished': True, 'thumb': _thumb(m.get('art'), 'poster', 'thumb'),
                    'logged': False})
    for e in episodes:
        when = parse_dt(e.get('lastplayed'))
        if when is None or _int(e.get('playcount')) <= 0 or ('episode', _int(e.get('episodeid'))) in logged:
            continue
        out.append({'when': when, 'kind': 'episode', 'dbid': _int(e.get('episodeid')),
                    'title': e.get('title') or '', 'showtitle': e.get('showtitle') or '',
                    'season': _int(e.get('season')), 'episode': _int(e.get('episode')),
                    'year': 0, 'seconds': float(_int(e.get('runtime'))), 'finished': True,
                    'thumb': _thumb(e.get('art'), 'tvshow.poster', 'season.poster', 'thumb'),
                    'logged': False})
    out.sort(key=lambda h: h['when'], reverse=True)
    return out


def streaks(days, today):
    """days: set of date objects with any viewing. Returns current, longest and its span.
    The current streak survives until the end of the day after the last viewing, so it
    does not drop to zero every morning before you have watched anything."""
    if not days:
        return {'current': 0, 'longest': 0, 'longest_from': None, 'longest_to': None,
                'current_from': None, 'alive_today': False}
    cur, start = 0, None
    d = today if today in days else today - timedelta(days=1)
    while d in days:
        cur += 1
        start = d
        d -= timedelta(days=1)
    longest, lf, lt = 0, None, None
    run, rf = 0, None
    prev = None
    for d in sorted(days):
        if prev is not None and d == prev + timedelta(days=1):
            run += 1
        else:
            run, rf = 1, d
        if run > longest:
            longest, lf, lt = run, rf, d
        prev = d
    return {'current': cur, 'longest': longest, 'longest_from': lf, 'longest_to': lt,
            'current_from': start, 'alive_today': today in days}


def top_actors(movies, episodes, tvshows, depth=CAST_DEPTH):
    """Actors ranked by how many watched titles they are in (a series counts once,
    the number of its episodes you watched breaks ties)."""
    acc = {}

    def add(member, kind, title, eps=0):
        name = (member.get('name') or '').strip()
        if not name:
            return
        a = acc.setdefault(name, {'name': name, 'movies': 0, 'shows': 0, 'episodes': 0,
                                  'thumb': '', 'titles': []})
        if not a['thumb'] and member.get('thumbnail'):
            a['thumb'] = member['thumbnail']
        if kind == 'movie':
            a['movies'] += 1
        else:
            a['shows'] += 1
            a['episodes'] += eps
        a['titles'].append(title)

    def billed(cast):
        cast = sorted(cast or [], key=lambda c: _int(c.get('order')))
        return cast[:depth]

    for m in movies:
        if _int(m.get('playcount')) > 0:
            for c in billed(m.get('cast')):
                add(c, 'movie', m.get('title') or '')
    eps_by_show = Counter(_int(e.get('tvshowid')) for e in episodes if _int(e.get('playcount')) > 0)
    for s in tvshows:
        n = eps_by_show.get(_int(s.get('tvshowid')), 0) or _int(s.get('watchedepisodes'))
        if n <= 0:
            continue
        for c in billed(s.get('cast')):
            add(c, 'show', s.get('title') or '', n)
    ranked = sorted(acc.values(), key=lambda a: (-(a['movies'] + a['shows']), -a['episodes'], a['name']))
    return ranked


def summarize(movies, episodes, tvshows, sessions, today=None, movies_total=None, episodes_total=None):
    today = today or date.today()
    wm = [m for m in movies if _int(m.get('playcount')) > 0]
    we = [e for e in episodes if _int(e.get('playcount')) > 0]
    movie_secs = sum(_int(m.get('runtime')) * _int(m.get('playcount')) for m in wm)
    ep_secs = sum(_int(e.get('runtime')) * _int(e.get('playcount')) for e in we)
    # things played that are not in the library (files, streams) only exist in the log
    other_secs = sum(float(s.get('seconds') or 0) for s in sessions
                     if (s.get('mediatype') or 'other') not in ('movie', 'episode') or _int(s.get('dbid')) <= 0)

    hist = history(movies, episodes, sessions)
    per_day = defaultdict(float)
    per_month = defaultdict(float)
    hours = Counter()
    weekdays = Counter()
    late_nights = set()
    for h in hist:
        d = h['when'].date()
        per_day[d] += h['seconds']
        per_month[(d.year, d.month)] += h['seconds']
        hours[h['when'].hour] += 1
        weekdays[h['when'].weekday()] += 1
        if 0 <= h['when'].hour < 4:
            late_nights.add(d)
    days = set(per_day)
    st = streaks(days, today)

    shows_started = [s for s in tvshows if _int(s.get('watchedepisodes')) > 0]
    shows_done = [s for s in shows_started
                  if _int(s.get('episode')) > 0 and _int(s.get('watchedepisodes')) >= _int(s.get('episode'))]
    genres = Counter()
    for m in wm:
        for g in m.get('genre') or []:
            genres[g] += 1
    for s in shows_started:
        for g in s.get('genre') or []:
            genres[g] += 1

    # the last 12 months, oldest first
    months = []
    y, mo = today.year, today.month
    for _ in range(12):
        months.append((y, mo))
        mo -= 1
        if mo == 0:
            y, mo = y - 1, 12
    months.reverse()
    chart = [{'year': y, 'month': mo, 'label': SHORT_MONTHS[mo - 1],
              'hours': per_month.get((y, mo), 0.0) / 3600.0} for (y, mo) in months]

    week_start = today - timedelta(days=6)
    best_day = max(per_day.items(), key=lambda kv: kv[1]) if per_day else (None, 0)
    rewatched = max(wm, key=lambda m: _int(m.get('playcount'))) if wm else None
    actors = top_actors(movies, episodes, tvshows)

    return {
        'movies_watched': len(wm),
        'movies_total': movies_total if movies_total is not None else len(movies),
        'movie_plays': sum(_int(m.get('playcount')) for m in wm),
        'episodes_watched': len(we),
        'episodes_total': episodes_total if episodes_total is not None else len(episodes),
        'shows_started': len(shows_started),
        'shows_completed': len(shows_done),
        'hours_movies': movie_secs / 3600.0,
        'hours_episodes': ep_secs / 3600.0,
        'hours_other': other_secs / 3600.0,
        'hours_total': (movie_secs + ep_secs + other_secs) / 3600.0,
        'hours_week': sum(v for d, v in per_day.items() if week_start <= d <= today) / 3600.0,
        'hours_month': per_month.get((today.year, today.month), 0.0) / 3600.0,
        'active_days': len(days),
        'streak': st,
        'best_day': best_day[0], 'best_day_hours': best_day[1] / 3600.0,
        'fav_weekday': weekdays.most_common(1)[0][0] if weekdays else None,
        'fav_hour': hours.most_common(1)[0][0] if hours else None,
        'late_nights': len(late_nights),
        'genres': genres.most_common(),
        'chart': chart,
        'history': hist,
        'actors': actors,
        'rewatched': rewatched,
        'old_movies': sum(1 for m in wm if 0 < _int(m.get('year')) < 1980),
        'first_seen': min(days) if days else None,
    }


# ---------- formatting helpers (Arabic) ----------

def fmt_hours(h):
    """1234.5 -> '1,234' ; 7.25 -> '7.3' ; 0.4 -> '0.4'."""
    if h >= 100:
        return '{:,}'.format(int(round(h)))
    return ('%.1f' % h).rstrip('0').rstrip('.') if h else '0'


def fmt_duration(seconds):
    m = int(round(seconds / 60.0))
    if m < 60:
        return '%d د' % m
    return '%d س %02d د' % (m // 60, m % 60)


def fmt_date(d):
    if d is None:
        return '—'
    return '%d %s %d' % (d.day, GREG_MONTHS[d.month - 1], d.year)


def fmt_when(dt, today):
    d = dt.date()
    if d == today:
        day = 'اليوم'
    elif d == today - timedelta(days=1):
        day = 'أمس'
    elif (today - d).days < 7:
        day = WEEKDAYS[d.weekday()]
    else:
        day = fmt_date(d)
    h = dt.hour % 12 or 12
    return '%s  %d:%02d %s' % (day, h, dt.minute, 'ص' if dt.hour < 12 else 'م')


def count(n, one, two, few, many):
    """Arabic number agreement: count(n, 'فيلم', 'فيلمان', 'أفلام', 'فيلماً').
    1 فيلم, فيلمان, 3-10 أفلام, 11-99 فيلماً, 100 فيلم, 103 أفلام, 111 فيلماً."""
    n = int(n)
    num = '{:,}'.format(n)
    if n == 2:
        return two
    r = n % 100
    if n == 1 or (n > 100 and r in (0, 1, 2)) or (n >= 100 and r == 0):
        return '%s %s' % (num, one)
    if 3 <= r <= 10:
        return '%s %s' % (num, few)
    return '%s %s' % (num, many)


def days_word(n):
    return count(n, 'يوم', 'يومان', 'أيام', 'يوماً')


def fmt_hour_range(h):
    if h is None:
        return '—'
    a, b = h % 12 or 12, (h + 1) % 12 or 12
    return '%d–%d %s' % (a, b, 'ص' if h < 12 else 'م')
