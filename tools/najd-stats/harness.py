# Runs script.najd.stats against fake Kodi modules and renders a rough preview of each tab.
import json, os, random, re, sys, time, types, tempfile
from datetime import datetime, timedelta, date

ADDON_DIR = sys.argv[1]
OUTDIR = sys.argv[2]
sys.path.insert(0, ADDON_DIR)
PROFILE = tempfile.mkdtemp()
random.seed(7)

# ---------------- fake library ----------------
ACTORS = ['ناصر القصبي', 'عبدالله السدحان', 'Tom Hanks', 'Leonardo DiCaprio', 'Cate Blanchett', 'Denzel Washington',
          'Meryl Streep', 'Brad Pitt', 'Scarlett Johansson', 'Morgan Freeman', 'Christian Bale', 'Natalie Portman',
          'Keanu Reeves', 'Matt Damon', 'Amy Adams', 'Hugh Jackman', 'Anne Hathaway', 'Joaquin Phoenix']
GENRES = ['دراما', 'أكشن', 'كوميديا', 'خيال علمي', 'جريمة', 'إثارة', 'رسوم متحركة', 'رعب', 'مغامرة', 'تاريخي', 'رومانسي']
now = datetime(2026, 11, 29, 20, 30)
movies = []
for i in range(1, 181):
    watched = random.random() < 0.7
    lp = now - timedelta(days=random.randint(0, 500), hours=random.randint(0, 20)) if watched else None
    movies.append({'movieid': i, 'title': 'فيلم رقم %d' % i, 'playcount': (random.choice([1, 1, 1, 2, 3]) if watched else 0),
                   'runtime': random.randint(85, 170) * 60, 'lastplayed': lp.strftime('%Y-%m-%d %H:%M:%S') if lp else '',
                   'cast': [{'name': n, 'order': k, 'thumbnail': ''} for k, n in enumerate(random.sample(ACTORS, 5))],
                   'genre': random.sample(GENRES, 2), 'year': random.randint(1960, 2025), 'art': {}})
shows, episodes = [], []
eid = 1
for s in range(1, 9):
    n = random.randint(8, 30)
    w = random.randint(0, n)
    shows.append({'tvshowid': s, 'title': 'مسلسل %d' % s, 'episode': n, 'watchedepisodes': w,
                  'cast': [{'name': x, 'order': k} for k, x in enumerate(random.sample(ACTORS, 4))],
                  'genre': random.sample(GENRES, 1), 'year': 2015, 'art': {}})
    for e in range(1, n + 1):
        lp = now - timedelta(days=random.randint(0, 60), hours=random.randint(0, 6)) if e <= w else None
        episodes.append({'episodeid': eid, 'tvshowid': s, 'showtitle': 'مسلسل %d' % s, 'title': 'الحلقة %d' % e,
                         'playcount': 1 if e <= w else 0, 'runtime': 45 * 60,
                         'lastplayed': lp.strftime('%Y-%m-%d %H:%M:%S') if lp else '', 'season': 1, 'episode': e, 'art': {}})
        eid += 1


def flt(items, params):
    f = params.get('filter')
    if f and f.get('field') == 'playcount':
        items = [x for x in items if x['playcount'] > 0]
    lim = params.get('limits')
    if lim:
        return items[lim['start']:lim['end']], len(items)
    return items, len(items)


PLAYING = {'item': None, 'time': 0.0, 'total': 0.0}


def execute(req):
    r = json.loads(req)
    m, p = r['method'], r.get('params', {})
    if m == 'VideoLibrary.GetMovies':
        it, tot = flt(movies, p); res = {'movies': it, 'limits': {'total': tot}}
    elif m == 'VideoLibrary.GetEpisodes':
        it, tot = flt(episodes, p); res = {'episodes': it, 'limits': {'total': tot}}
    elif m == 'VideoLibrary.GetTVShows':
        res = {'tvshows': shows}
    elif m == 'Player.GetActivePlayers':
        res = [{'playerid': 1, 'type': 'video'}] if PLAYING['item'] else []
    elif m == 'Player.GetItem':
        res = {'item': PLAYING['item']}
    else:
        res = {}
    return json.dumps({'id': 1, 'jsonrpc': '2.0', 'result': res})


# ---------------- fake kodi modules ----------------
xbmc = types.ModuleType('xbmc')
xbmc.LOGWARNING = xbmc.LOGERROR = xbmc.LOGINFO = 1
xbmc.log = lambda msg, lvl=0: print('LOG', msg)
xbmc.executeJSONRPC = execute
xbmc.getCondVisibility = lambda c: False


class Player(object):
    def isPlayingVideo(self):
        return PLAYING['item'] is not None

    def getTime(self):
        return PLAYING['time']

    def getTotalTime(self):
        return PLAYING['total']


class Monitor(object):
    def abortRequested(self):
        return True


xbmc.Player, xbmc.Monitor = Player, Monitor

SETTINGS = {'min_watch_sec': '60', 'min_length_min': '5', 'enabled': 'true', 'log_other': 'true',
            'use_library_dates': 'true', 'count_other': 'true', 'actors_max': '100'}


class Addon(object):
    def getSetting(self, k):
        return SETTINGS.get(k, '')

    def getAddonInfo(self, k):
        return {'profile': PROFILE, 'path': ADDON_DIR, 'icon': 'icon.png'}[k]


xbmcaddon = types.ModuleType('xbmcaddon'); xbmcaddon.Addon = Addon
xbmcvfs = types.ModuleType('xbmcvfs'); xbmcvfs.translatePath = lambda p: p


class ListItem(object):
    def __init__(self, label='', label2=''):
        self.label, self.label2, self.props, self.art = label, label2, {}, {}

    def setProperty(self, k, v): self.props[k] = v
    def getProperty(self, k): return self.props.get(k, '')
    def setArt(self, a): self.art.update(a)
    def getLabel(self): return self.label
    def getLabel2(self): return self.label2


class Ctl(object):
    def __init__(self, cid):
        self.cid, self.items, self.x, self.y, self.h, self.visible = cid, [], None, None, None, True

    def reset(self): self.items = []
    def addItems(self, it): self.items += it
    def size(self): return len(self.items)
    def setPosition(self, x, y): self.x, self.y = x, y
    def setHeight(self, h): self.h = h
    def setVisible(self, v): self.visible = v
    def getSelectedItem(self): return self.items[0] if self.items else None


class WindowXMLDialog(object):
    def __init__(self, *a, **k):
        self.props, self.ctls = {}, {}

    def setProperty(self, k, v): self.props[k] = v
    def getProperty(self, k): return self.props.get(k, '')
    def getControl(self, cid): return self.ctls.setdefault(cid, Ctl(cid))
    def setFocusId(self, cid): self.focus = cid
    def getFocusId(self): return getattr(self, 'focus', 9101)
    def close(self): pass


xbmcgui = types.ModuleType('xbmcgui')
xbmcgui.ListItem, xbmcgui.WindowXMLDialog = ListItem, WindowXMLDialog
xbmcgui.Dialog = lambda: types.SimpleNamespace(textviewer=lambda *a: None, notification=lambda *a: None)
for name, mod in (('xbmc', xbmc), ('xbmcaddon', xbmcaddon), ('xbmcvfs', xbmcvfs), ('xbmcgui', xbmcgui)):
    sys.modules[name] = mod

# ---------------- service simulation ----------------
import service  # noqa: E402
from resources.lib.db import Store  # noqa: E402
store = Store(PROFILE)
tr = service.Tracker(store)
for k in range(1, 12):     # 11 days in a row, ending today
    PLAYING.update(item={'type': 'movie', 'id': k, 'title': 'فيلم رقم %d' % k, 'runtime': 6000, 'art': {}},
                   time=0.0, total=6000.0)
    tr.onAVStarted()
    for step in range(1500):   # 3000 s of playback in 2 s ticks, with one seek and a pause
        if step == 500:
            PLAYING['time'] += 900          # seek: not counted
        elif 700 <= step < 760:
            pass                            # paused
        else:
            PLAYING['time'] += 2.0
        tr._sample()
    PLAYING['item'] = None
    tr.onPlayBackStopped()
    with store._c() as c:   # move it to the right day
        sid = c.execute('select max(id) from sessions').fetchone()[0]
        st = time.mktime((now - timedelta(days=11 - k)).timetuple())
        c.execute('update sessions set start=?, "end"=? where id=?', (st, st + 3600, sid))
rows = store.sessions(60)
print('sessions logged:', len(rows), 'seconds of first:', rows[0]['seconds'], 'finished:', rows[0]['finished'])
assert 2860 <= rows[0]['seconds'] <= 2890, rows[0]['seconds']   # 1500 ticks - 1 seek - 60 paused = 1439*2

# short clip is dropped
PLAYING.update(item={'type': 'unknown', 'label': 'trailer', 'art': {}}, time=0.0, total=120.0)
tr.onAVStarted(); assert tr.sid is None, 'clip under min length should be ignored'
PLAYING['item'] = None

# ---------------- window ----------------
from resources.lib import gui  # noqa: E402
w = gui.StatsWindow(addon=Addon())
w.onInit()
for _ in range(100):
    if w.props.get('NajdStats.Ready') or w.props.get('NajdStats.Error'):
        break
    time.sleep(0.05)
time.sleep(0.1)
assert w.props.get('NajdStats.Ready') == 'true', w.props
for k in sorted(w.props):
    if not re.match(r'NajdStats\.(A\d|M\d|FactK)', k):
        print('%-28s %s' % (k, w.props[k]))
print('facts:', [(w.props['NajdStats.FactK%d' % i], w.props['NajdStats.FactV%d' % i]) for i in range(8)])
print('actors:', len(w.ctls[5000].items), [(i.label, i.label2, i.props['step']) for i in w.ctls[5000].items[:3]])
print('history:', len(w.ctls[6000].items), [(i.label, i.props['when'], i.props['duration']) for i in w.ctls[6000].items[:3]])
print('ach:', len(w.ctls[7000].items), [(i.label, i.label2, i.props['tier'], i.props['progress']) for i in w.ctls[7000].items[:4]])
w.onClick(6102); print('filter movies ->', len(w.ctls[6000].items))
w.onClick(6101)

json.dump({'props': w.props,
           'lists': {str(cid): [{'label': i.label, 'label2': i.label2, 'props': i.props, 'art': i.art}
                                for i in c.items[:12]] for cid, c in w.ctls.items() if c.items},
           'ctls': {str(cid): [c.x, c.y, c.h, c.visible] for cid, c in w.ctls.items() if c.h is not None or c.x is not None}},
          open(os.path.join(OUTDIR, 'state.json'), 'w'), ensure_ascii=False, indent=0)
print('harness ok')
