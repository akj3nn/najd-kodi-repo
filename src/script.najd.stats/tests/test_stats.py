# -*- coding: utf-8 -*-
"""python3 -m unittest discover -s tests   (from the add-on folder; needs no Kodi)"""
import os
import sys
import time
import unittest
from datetime import date, datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from resources.lib import stats as S          # noqa: E402
from resources.lib import achievements as A   # noqa: E402

TODAY = date(2026, 11, 29)


def ts(d, h=21):
    return time.mktime(datetime(d.year, d.month, d.day, h).timetuple())


def movie(i, pc=1, runtime=7200, last='2026-11-20 21:00:00', cast=(), year=2010, genre=('دراما',)):
    return {'movieid': i, 'title': 'فيلم %d' % i, 'playcount': pc, 'runtime': runtime, 'lastplayed': last,
            'cast': [{'name': n, 'order': k, 'thumbnail': ''} for k, n in enumerate(cast)],
            'year': year, 'genre': list(genre), 'art': {'poster': 'p%d.jpg' % i}}


class StreakTest(unittest.TestCase):
    def test_current_and_longest(self):
        days = {TODAY - timedelta(days=k) for k in range(4)} | {date(2026, 1, d) for d in range(1, 11)}
        st = S.streaks(days, TODAY)
        self.assertEqual(st['current'], 4)
        self.assertEqual(st['longest'], 10)
        self.assertEqual(st['longest_from'], date(2026, 1, 1))
        self.assertTrue(st['alive_today'])

    def test_streak_survives_until_tomorrow(self):
        days = {TODAY - timedelta(days=k) for k in range(1, 4)}
        st = S.streaks(days, TODAY)
        self.assertEqual(st['current'], 3)
        self.assertFalse(st['alive_today'])
        self.assertEqual(S.streaks({TODAY - timedelta(days=2)}, TODAY)['current'], 0)

    def test_empty(self):
        self.assertEqual(S.streaks(set(), TODAY)['longest'], 0)


class SummaryTest(unittest.TestCase):
    def setUp(self):
        self.movies = [movie(1, 2, cast=('أ', 'ب')), movie(2, cast=('أ',), year=1975, genre=('كوميديا',)),
                       movie(3, pc=0, cast=('ج',))]
        self.episodes = [{'episodeid': 10 + k, 'tvshowid': 5, 'showtitle': 'مسلسل', 'title': 'ح%d' % k,
                          'playcount': 1, 'runtime': 2700, 'lastplayed': '2026-11-2%d 22:00:00' % k,
                          'season': 1, 'episode': k, 'art': {}} for k in range(1, 4)]
        self.shows = [{'tvshowid': 5, 'title': 'مسلسل', 'episode': 3, 'watchedepisodes': 3,
                       'cast': [{'name': 'ب', 'order': 0}], 'genre': ['دراما']}]
        # movie 1 was also logged by the service today: its history entry must come from the log
        self.sessions = [{'start': ts(TODAY, 1), 'end': ts(TODAY, 3), 'seconds': 6000, 'mediatype': 'movie',
                          'dbid': 1, 'title': 'فيلم 1', 'finished': 1},
                         {'start': ts(TODAY - timedelta(days=1)), 'end': 0, 'seconds': 1800,
                          'mediatype': 'other', 'dbid': 0, 'title': 'clip.mkv', 'finished': 0}]

    def test_totals(self):
        s = S.summarize(self.movies, self.episodes, self.shows, self.sessions, TODAY)
        self.assertEqual(s['movies_watched'], 2)
        self.assertEqual(s['movie_plays'], 3)
        self.assertEqual(s['episodes_watched'], 3)
        self.assertEqual(s['shows_completed'], 1)
        self.assertAlmostEqual(s['hours_movies'], 6.0)
        self.assertAlmostEqual(s['hours_episodes'], 2.25)
        self.assertAlmostEqual(s['hours_other'], 0.5)
        self.assertEqual(s['old_movies'], 1)
        self.assertEqual(s['late_nights'], 1)       # logged session at 01:00

    def test_history_prefers_log(self):
        s = S.summarize(self.movies, self.episodes, self.shows, self.sessions, TODAY)
        m1 = [h for h in s['history'] if h['kind'] == 'movie' and h['dbid'] == 1]
        self.assertEqual(len(m1), 1)
        self.assertTrue(m1[0]['logged'])
        self.assertEqual(s['history'][0]['dbid'], 1)  # newest first
        self.assertEqual(len(s['history']), 1 + 1 + 1 + 3)

    def test_actors(self):
        s = S.summarize(self.movies, self.episodes, self.shows, self.sessions, TODAY)
        names = [a['name'] for a in s['actors']]
        self.assertEqual(names[:2], ['ب', 'أ'])   # both in 2 titles; ب wins the tie with 3 episodes
        b = [a for a in s['actors'] if a['name'] == 'ب'][0]
        self.assertEqual((b['movies'], b['shows'], b['episodes']), (1, 1, 3))
        self.assertNotIn('ج', names)               # only in an unwatched movie

    def test_chart(self):
        s = S.summarize(self.movies, self.episodes, self.shows, self.sessions, TODAY)
        self.assertEqual(len(s['chart']), 12)
        self.assertEqual((s['chart'][-1]['year'], s['chart'][-1]['month']), (2026, 11))
        self.assertEqual((s['chart'][0]['year'], s['chart'][0]['month']), (2025, 12))
        self.assertGreater(s['chart'][-1]['hours'], 0)

    def test_achievements(self):
        s = S.summarize(self.movies, self.episodes, self.shows, self.sessions, TODAY)
        unlocked, nxt, later = A.build(s)
        keys = {b['key'] for b in unlocked}
        self.assertIn('movies_1', keys)
        self.assertIn('completed_1', keys)
        self.assertIn('classic_1', keys)
        self.assertEqual(len({b['ladder'] for b in nxt}), len(nxt))   # one "next" per ladder
        self.assertEqual(len(unlocked) + len(nxt) + len(later), sum(len(l[5]) for l in A.LADDERS))

    def test_empty_library(self):
        s = S.summarize([], [], [], [], TODAY)
        self.assertEqual(s['hours_total'], 0)
        A.build(s)


class FormatTest(unittest.TestCase):
    def test_formats(self):
        self.assertEqual(S.fmt_hours(1234.4), '1,234')
        self.assertEqual(S.fmt_hours(7.25), '7.2')
        self.assertEqual(S.fmt_hours(3.0), '3')
        self.assertEqual(S.fmt_duration(5400), '1 س 30 د')
        self.assertEqual(S.days_word(5), '5 أيام')
        self.assertEqual(S.days_word(12), '12 يوماً')
        self.assertEqual(S.fmt_when(datetime(2026, 11, 29, 21, 5), TODAY), 'اليوم  9:05 م')


if __name__ == '__main__':
    unittest.main()
