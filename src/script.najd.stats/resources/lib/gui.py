# -*- coding: utf-8 -*-
"""The Najd Stats window: four tabs (overview, actors, history, achievements), RTL."""
import threading
from datetime import date

import xbmc
import xbmcaddon
import xbmcgui
import xbmcvfs

from resources.lib import stats as S
from resources.lib import achievements as A
from resources.lib.db import Store
from resources.lib.library import load

_ACTION_CLOSE = (9, 10, 92, 247)
TABS = {9101: 'overview', 9102: 'actors', 9103: 'history', 9104: 'achievements'}
TAB_FOCUS = {'actors': 5000, 'history': 6000, 'achievements': 7000}
ACTOR_LIST, HISTORY_LIST, ACH_LIST = 5000, 6000, 7000
FILTERS = {6101: 'all', 6102: 'movie', 6103: 'episode'}
SETTINGS_BTN, REFRESH_BTN = 9105, 9106

# chart geometry (must match najd-stats.xml)
CHART_RIGHT, CHART_W, BAR_W, BAR_BOTTOM, BAR_MAX = 1220, 1084, 52, 820, 230
STRIP = 10           # actors shown on the overview strip
HISTORY_MAX = 500


def _p(v):
    return '{:,}'.format(int(v))


def _count(n, one, few, many):
    return S.count(n, one, {'فيلم': 'فيلمان', 'مسلسل': 'مسلسلان'}.get(one, one), few, many)


class StatsWindow(xbmcgui.WindowXMLDialog):
    def __init__(self, *args, **kwargs):
        super(StatsWindow, self).__init__(*args, **kwargs)
        self.addon = kwargs.get('addon')
        self.summary = None
        self.badges = None
        self.filter = 'all'
        self.tab = 'overview'
        self._lock = threading.Lock()

    # ---------- life cycle ----------
    def onInit(self):
        self.setProperty('NajdStats.Tab', self.tab)
        self.setProperty('NajdStats.Filter', self.filter)
        if self.summary is None:
            self.refresh()

    def refresh(self):
        self.setProperty('NajdStats.Loading', 'true')
        t = threading.Thread(target=self._load)
        t.daemon = True
        t.start()

    def _load(self):
        if not self._lock.acquire(False):
            return
        try:
            lib = load()
            min_sec = int(self.addon.getSetting('min_watch_sec') or 60)
            store = Store(xbmcvfs.translatePath(self.addon.getAddonInfo('profile')))
            sessions = store.sessions(min_sec)
            if self.addon.getSetting('use_library_dates') == 'false':
                for m in lib['movies']:
                    m['lastplayed'] = ''
                for e in lib['episodes']:
                    e['lastplayed'] = ''
            if self.addon.getSetting('count_other') == 'false':
                sessions = [s for s in sessions if s.get('mediatype') in ('movie', 'episode')]
            self.summary = S.summarize(lib['movies'], lib['episodes'], lib['tvshows'], sessions,
                                       date.today(), lib['movies_total'], lib['episodes_total'])
            self.badges = A.build(self.summary)
            self._fill()
        except Exception as exc:
            xbmc.log('[NajdStats] load failed: %s' % exc, xbmc.LOGERROR)
            import traceback
            xbmc.log(traceback.format_exc(), xbmc.LOGERROR)
            self.setProperty('NajdStats.Error', 'تعذّر قراءة المكتبة')
        finally:
            self.setProperty('NajdStats.Loading', '')
            self._lock.release()

    # ---------- filling ----------
    def _fill(self):
        s = self.summary
        today = date.today()
        st = s['streak']
        self.setProperty('NajdStats.Error', '')
        self.setProperty('NajdStats.Empty', 'true' if not (s['movies_watched'] or s['episodes_watched'] or s['history']) else '')
        self.setProperty('NajdStats.Subtitle',
                         ('منذ %s  •  شاهدت في %s' % (S.fmt_date(s['first_seen']), S.days_word(s['active_days'])))
                         if s['first_seen'] else 'لا توجد مشاهدات مسجّلة بعد')
        # cards
        self.setProperty('NajdStats.Movies', _p(s['movies_watched']))
        self.setProperty('NajdStats.MoviesSub', 'من أصل %s  •  %s'
                         % (_p(s['movies_total']),
                            S.count(s['movie_plays'], 'مشاهدة', 'مشاهدتان', 'مشاهدات', 'مشاهدة')))
        self.setProperty('NajdStats.Hours', S.fmt_hours(s['hours_total']))
        sub = 'أفلام %s  •  حلقات %s' % (S.fmt_hours(s['hours_movies']), S.fmt_hours(s['hours_episodes']))
        if s['hours_other'] >= 1:
            sub += '  •  أخرى %s' % S.fmt_hours(s['hours_other'])
        self.setProperty('NajdStats.HoursSub', sub)
        self.setProperty('NajdStats.Episodes', _p(s['episodes_watched']))
        self.setProperty('NajdStats.EpisodesSub', '%s  •  %s مكتملة'
                         % (_count(s['shows_started'], 'مسلسل', 'مسلسلات', 'مسلسلاً'), _p(s['shows_completed'])))
        self.setProperty('NajdStats.Streak', _p(st['current']))
        self.setProperty('NajdStats.StreakAlive', 'true' if st['alive_today'] else '')
        self.setProperty('NajdStats.StreakSub', 'أطول سلسلة: %s' % S.days_word(st['longest']) if st['longest'] else 'ابدأ سلسلتك اليوم')
        self.setProperty('NajdStats.StreakHint', '' if st['alive_today'] or not st['current']
                         else 'شاهد اليوم لتستمر')

        # quick facts
        facts = [
            ('هذا الأسبوع', '%s ساعة' % S.fmt_hours(s['hours_week'])),
            ('هذا الشهر', '%s ساعة' % S.fmt_hours(s['hours_month'])),
            ('أيام النشاط', _p(s['active_days'])),
            ('أطول سلسلة', ('%s  (%s)' % (S.days_word(st['longest']), S.fmt_date(st['longest_from'])))
             if st['longest'] else '—'),
            ('أكثر يوم مشاهدة', ('%s  •  %s س' % (S.fmt_date(s['best_day']), S.fmt_hours(s['best_day_hours'])))
             if s['best_day'] else '—'),
            ('يومك المفضّل', S.WEEKDAYS[s['fav_weekday']] if s['fav_weekday'] is not None else '—'),
            ('وقتك المفضّل', S.fmt_hour_range(s['fav_hour'])),
            ('أكثر تصنيف', s['genres'][0][0] if s['genres'] else '—'),
        ]
        for i, (k, v) in enumerate(facts):
            self.setProperty('NajdStats.FactK%d' % i, k)
            self.setProperty('NajdStats.FactV%d' % i, v)

        self._fill_chart()
        # actors strip on the overview
        for i in range(STRIP):
            a = s['actors'][i] if i < len(s['actors']) else None
            self.setProperty('NajdStats.A%dName' % i, a['name'] if a else '')
            self.setProperty('NajdStats.A%dThumb' % i, a['thumb'] if a else '')
            self.setProperty('NajdStats.A%dCount' % i, self._actor_count(a) if a else '')
        self._fill_actors()
        self._fill_history()
        self._fill_achievements()
        self.setProperty('NajdStats.Ready', 'true')

    def _fill_chart(self):
        chart = self.summary['chart']
        top = max([c['hours'] for c in chart] + [1.0])
        self.setProperty('NajdStats.ChartEmpty', '' if any(c['hours'] > 0 for c in chart) else 'true')
        slot = CHART_W / 12.0
        for i, c in enumerate(chart):            # i = 0 is the oldest month, drawn at the right
            x = int(CHART_RIGHT - (i + 1) * slot + (slot - BAR_W) / 2.0)
            h = int(round(BAR_MAX * c['hours'] / top)) if c['hours'] > 0 else 0
            h = max(h, 6) if c['hours'] > 0 else 0
            try:
                bar = self.getControl(3001 + i)
                bar.setPosition(x, BAR_BOTTOM - h)
                bar.setHeight(max(1, h))
                bar.setVisible(h > 0)
                val = self.getControl(3101 + i)
                val.setPosition(int(x - (slot - BAR_W) / 2.0), BAR_BOTTOM - h - 40)
            except Exception:
                pass
            self.setProperty('NajdStats.M%dLabel' % i, c['label'])
            self.setProperty('NajdStats.M%dValue' % i, S.fmt_hours(c['hours']) if c['hours'] >= 0.05 else '')
            self.setProperty('NajdStats.M%dNow' % i, 'true' if i == 11 else '')

    @staticmethod
    def _actor_count(a):
        parts = []
        if a['movies']:
            parts.append(_count(a['movies'], 'فيلم', 'أفلام', 'فيلماً'))
        if a['shows']:
            parts.append(_count(a['shows'], 'مسلسل', 'مسلسلات', 'مسلسلاً'))
        return '  •  '.join(parts)

    def _fill_actors(self):
        actors = self.summary['actors'][:int(self.addon.getSetting('actors_max') or 100)]
        top = (actors[0]['movies'] + actors[0]['shows']) if actors else 1
        items = []
        for i, a in enumerate(actors):
            li = xbmcgui.ListItem(label=a['name'], label2=self._actor_count(a))
            if a['thumb']:
                li.setArt({'thumb': a['thumb']})
            li.setProperty('rank', str(i + 1))
            n = a['movies'] + a['shows']
            li.setProperty('step', '%02d' % int(round(20.0 * n / top)))
            li.setProperty('episodes', ('%s حلقة' % _p(a['episodes'])) if a['episodes'] else '')
            titles = sorted(set(a['titles']))
            li.setProperty('titles', '[CR]'.join(titles[:40]) + ('[CR]…' if len(titles) > 40 else ''))
            items.append(li)
        self.setProperty('NajdStats.ActorsCount', _p(len(self.summary['actors'])))
        self._set_list(ACTOR_LIST, items)

    def _fill_history(self):
        today = date.today()
        rows = [h for h in self.summary['history'] if self.filter == 'all' or h['kind'] == self.filter]
        items = []
        for h in rows[:HISTORY_MAX]:
            if h['kind'] == 'episode':
                title = h['showtitle'] or h['title']
                sub = 'م%d ح%d  •  %s' % (h['season'], h['episode'], h['title']) if h['season'] or h['episode'] else h['title']
                kind = 'حلقة'
            elif h['kind'] == 'movie':
                title, sub, kind = h['title'], (str(h['year']) if h['year'] else ''), 'فيلم'
            else:
                title, sub, kind = h['title'], '', 'فيديو'
            li = xbmcgui.ListItem(label=title, label2=sub)
            if h['thumb']:
                li.setArt({'thumb': h['thumb']})
            li.setProperty('when', S.fmt_when(h['when'], today))
            dur = S.fmt_duration(h['seconds']) if h['seconds'] else ''
            li.setProperty('duration', ('≈ ' + dur) if (dur and not h['logged']) else dur)
            li.setProperty('kind', kind)
            li.setProperty('finished', 'true' if h['finished'] else '')
            li.setProperty('logged', 'true' if h['logged'] else '')
            items.append(li)
        self.setProperty('NajdStats.HistoryCount', _p(len(rows)))
        self.setProperty('NajdStats.HistoryLogged', _p(sum(1 for h in self.summary['history'] if h['logged'])))
        self.setProperty('NajdStats.HistoryEmpty', '' if items else 'true')
        self._set_list(HISTORY_LIST, items)

    def _fill_achievements(self):
        unlocked, nxt, later = self.badges
        items = []
        for r in A.tracks(self.summary):
            li = xbmcgui.ListItem(label=r['title'], label2=r['desc'])
            li.setProperty('tier', r['tier'])
            li.setProperty('icon', r['icon'])
            li.setProperty('done', 'true' if r['complete'] else '')
            li.setProperty('started', 'true' if r['level'] else '')
            if r['level']:
                info = 'المستوى %d من %d  •  %s' % (r['level'], r['levels'], A.TIER_NAMES[r['tier']])
            else:
                info = 'لم يُفتح بعد  •  %d مستويات' % r['levels']
            li.setProperty('levelinfo', info)
            li.setProperty('progress', 'اكتمل المسار' if r['complete'] else
                           '%s / %s' % (_p(min(r['value'], r['target'])), _p(r['target'])))
            li.setProperty('step', '%02d' % int(r['pct'] / 5))
            items.append(li)
        total = len(unlocked) + len(nxt) + len(later)
        self.setProperty('NajdStats.AchDone', _p(len(unlocked)))
        self.setProperty('NajdStats.AchTotal', _p(total))
        for t in A.TIERS:
            self.setProperty('NajdStats.Ach_%s' % t, _p(sum(1 for b in unlocked if b['tier'] == t)))
        self._set_list(ACH_LIST, items)

    def _set_list(self, cid, items):
        try:
            c = self.getControl(cid)
            c.reset()
            c.addItems(items)
        except Exception as exc:
            xbmc.log('[NajdStats] list %d: %s' % (cid, exc), xbmc.LOGWARNING)

    # ---------- input ----------
    def _set_tab(self, tab):
        if tab != self.tab:
            self.tab = tab
            self.setProperty('NajdStats.Tab', tab)

    def onFocus(self, cid):
        if cid in TABS:
            self._set_tab(TABS[cid])

    def onClick(self, cid):
        if cid in TABS:
            self._set_tab(TABS[cid])
            target = TAB_FOCUS.get(TABS[cid])
            if target and self.summary:
                try:
                    if self.getControl(target).size():
                        self.setFocusId(target)
                except Exception:
                    pass
        elif cid in FILTERS:
            self.filter = FILTERS[cid]
            self.setProperty('NajdStats.Filter', self.filter)
            if self.summary:
                self._fill_history()
        elif cid == SETTINGS_BTN:
            self.addon.openSettings()
            self.addon = xbmcaddon.Addon()
            self.refresh()
        elif cid == REFRESH_BTN:
            self.refresh()
        elif cid == ACTOR_LIST:
            self._actor_details()

    def _actor_details(self):
        try:
            li = self.getControl(ACTOR_LIST).getSelectedItem()
        except Exception:
            return
        if li is None:
            return
        body = li.getLabel2() + ('  •  ' + li.getProperty('episodes') if li.getProperty('episodes') else '')
        body += '[CR][CR]' + li.getProperty('titles')
        xbmcgui.Dialog().textviewer(li.getLabel(), body)

    def onAction(self, action):
        if action.getId() in _ACTION_CLOSE:
            fid = self.getFocusId()
            if fid not in TABS and fid not in (SETTINGS_BTN, REFRESH_BTN):
                # first back press returns to the tab row, the second one closes
                for k, v in TABS.items():
                    if v == self.tab:
                        self.setFocusId(k)
                        return
            self.close()


def open_window(addon):
    w = StatsWindow('najd-stats.xml', addon.getAddonInfo('path'), 'Default', '1080i', addon=addon)
    w.doModal()
    del w
