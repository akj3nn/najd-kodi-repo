# -*- coding: utf-8 -*-
"""Tests of the data side of «واجهة نجد» with a fake JSON-RPC.   python3 -m unittest discover -s tests"""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from resources.lib import data as D  # noqa: E402

MOVIE = {'movieid': 1, 'title': 'Silent Orbit', 'year': 2026, 'runtime': 6180, 'genre': ['Sci-Fi'],
         'plot': 'p', 'art': {'fanart': 'f.jpg', 'poster': 'p.jpg'}, 'resume': {'position': 600, 'total': 6180},
         'playcount': 1, 'file': '/m/silent.mkv'}
EP = {'episodeid': 7, 'title': 'Pilot', 'showtitle': 'Show', 'season': 1, 'episode': 1, 'runtime': 2700,
      'plot': '', 'art': {'tvshow.fanart': 'sf.jpg', 'thumb': 't.jpg'}, 'resume': {'position': 0, 'total': 0},
      'playcount': 0, 'file': '/s/e1.mkv'}
ADDONS = [{'addonid': 'plugin.video.b', 'name': 'B'}, {'addonid': 'plugin.video.a', 'name': 'A'},
          {'addonid': 'script.skinvariables', 'name': 'helper'}, {'addonid': 'script.najd.stats', 'name': 'Stats'}]


class FakeKodi(object):
    def __init__(self, tmdb=False):
        self.tmdb = tmdb
        self.calls = []

    def rpc(self, method, params=None):
        self.calls.append((method, params))
        if method == 'VideoLibrary.GetMovies':
            return {'movies': [MOVIE]}
        if method == 'VideoLibrary.GetEpisodes':
            return {'episodes': [EP]}
        if method == 'VideoLibrary.GetTVShows':
            return {'tvshows': []}
        if method == 'Addons.GetAddons':
            return {'addons': list(ADDONS)}
        return None

    def rpc_timeout(self, method, params, timeout):
        self.calls.append((method, params))
        return {'files': [{'label': '..'}, {'label': 'Trend', 'file': 'plugin://x/1', 'filetype': 'file',
                                             'art': {'fanart': 'tf.jpg'}}]}

    def addon_enabled(self, aid):
        return self.tmdb


class PageTests(unittest.TestCase):
    def test_every_tab_has_the_page_shape(self):
        src = D.Sources(FakeKodi())
        for key, _title in D.TABS:
            p = D.page(src, key)
            self.assertEqual(set(p), {'apps_title', 'apps', 'hero', 'rows', 'empty'}, key)
            for title, items in p['rows']:
                self.assertIsInstance(items, list)

    def test_home_without_tmdb_uses_the_library(self):
        src = D.Sources(FakeKodi(tmdb=False))
        p = D.page(src, 'home')
        self.assertEqual([t for t, _ in p['rows']], ['أكمل المشاهدة', 'الرائج الآن', 'جديد'])
        self.assertTrue(p['hero'] and all(h['art'].get('fanart') for h in p['hero']))
        self.assertEqual(p['rows'][1][1], [])                     # nothing online without TMDb Helper
        self.assertTrue(p['rows'][2][1])                          # new from the library instead

    def test_tmdb_rows_when_installed(self):
        k = FakeKodi(tmdb=True)
        p = D.page(D.Sources(k), 'movies')
        self.assertEqual([t for t, _ in p['rows']], ['سجل الأفلام', 'الأفضل هذا الأسبوع', 'الأفضل هذا الشهر'])
        self.assertEqual(p['rows'][1][1][0]['label'], 'Trend')    # '..' dropped
        paths = [c[1]['directory'] for c in k.calls if c[0] == 'Files.GetDirectory']
        self.assertTrue(any('vote_average.desc' in x for x in paths))

    def test_series_rows(self):
        p = D.page(D.Sources(FakeKodi(tmdb=True)), 'series')
        self.assertEqual([t for t, _ in p['rows']], ['سجل المسلسلات', 'الأشهر هذا الأسبوع', 'الأشهر هذا الشهر'])

    def test_apps_are_filtered_sorted_and_follow_the_chosen_order(self):
        src = D.Sources(FakeKodi())
        self.assertEqual([a['label'] for a in src.apps()], ['A', 'B', 'Stats'])
        chosen = src.apps(['plugin.video.b', 'script.skinvariables', 'plugin.video.a'])
        self.assertEqual([a['label'] for a in chosen], ['B', 'A'])
        self.assertEqual(chosen[0]['action'], ('folder', 'plugin://plugin.video.b/'))

    def test_chosen_apps_are_read_from_the_assistant(self):
        root = tempfile.mkdtemp()
        os.makedirs(os.path.join(root, 'script.najd.skinassistant'))
        os.makedirs(os.path.join(root, 'script.najd.home'))
        with open(os.path.join(root, 'script.najd.skinassistant', 'apps.json'), 'w') as f:
            json.dump(['plugin.video.b', 3], f)
        src = D.Sources(FakeKodi(), profile=os.path.join(root, 'script.najd.home'))
        self.assertEqual(src.chosen_apps(), ['plugin.video.b'])
        self.assertEqual(D.Sources(FakeKodi(), profile='/nonexistent').chosen_apps(), [])

    def test_home_ends_with_the_add_tile(self):
        p = D.page(D.Sources(FakeKodi()), 'home')
        self.assertEqual(p['apps'][-1]['action'], ('add', ''))
        self.assertTrue(all(a['action'][0] != 'add' for a in p['apps'][:-1]))

    def test_saved_apps_with_library_shortcuts(self):
        root = tempfile.mkdtemp()
        src = D.Sources(FakeKodi(), profile=os.path.join(root, 'script.najd.home'))
        src.save_apps(['najd:movies', 'plugin.video.b', 'plugin.gone'])
        self.assertEqual(src.chosen_apps(), ['najd:movies', 'plugin.video.b', 'plugin.gone'])
        tiles = src.apps(src.chosen_apps())
        self.assertEqual([t['id'] for t in tiles], ['najd:movies', 'plugin.video.b'])     # uninstalled dropped
        self.assertEqual(tiles[0]['action'][0], 'builtin')
        self.assertEqual(src.my_app_ids(), ['najd:movies', 'plugin.video.b'])
        # the apps tab offers every app plus the library shortcuts
        ids = [t['id'] for t in D.page(src, 'apps')['apps']]
        self.assertEqual(ids[:3], ['plugin.video.a', 'plugin.video.b', 'script.najd.stats'])
        self.assertEqual(ids[3:], list(D.BUILTIN_ORDER))

    def test_move(self):
        self.assertEqual(D.move(['a', 'b', 'c'], 'a', 1), ['b', 'a', 'c'])
        self.assertEqual(D.move(['a', 'b', 'c'], 'a', -1), ['a', 'b', 'c'])
        self.assertEqual(D.move(['a', 'b', 'c'], 'c', 1), ['a', 'b', 'c'])
        self.assertEqual(D.move(['a', 'b'], 'x', 1), ['a', 'b'])

    def test_looks(self):
        self.assertTrue(D.is_dark(0, 20) and D.is_dark(0, 3) and not D.is_dark(0, 12))
        self.assertFalse(D.is_dark(1, 23))
        self.assertTrue(D.is_dark(2, 12))
        self.assertEqual(D.window_xml(True), 'najd-home-dark.xml')
        here = os.path.join(os.path.dirname(__file__), '..', 'resources', 'skins', 'Default', '1080i')
        for dark in (True, False):
            self.assertTrue(os.path.exists(os.path.join(here, D.window_xml(dark))))

    def test_settings_tab_actions(self):
        p = D.page(D.Sources(FakeKodi()), 'settings')
        self.assertTrue(all(a['action'][0] == 'builtin' for a in p['apps']))
        acts = [a['action'] for a in p['apps']]
        for a in (('builtin', 'close'), ('builtin', 'account'), ('builtin', 'look')):
            self.assertIn(a, acts)

    def test_search(self):
        p = D.search_page(D.Sources(FakeKodi()), 'Sil"ent')
        self.assertEqual(p['rows'][0][1][0]['label'], 'Silent Orbit')
        self.assertEqual(p['empty'], '')

    def test_items(self):
        m = D.movie_item(MOVIE)
        self.assertEqual(m['action'], ('movieid', 1))
        self.assertTrue(0 < m['progress'] < 100)
        e = D.episode_item(EP)
        self.assertEqual(e['action'], ('episodeid', 7))
        self.assertEqual(e['art'].get('fanart'), 'sf.jpg')


if __name__ == '__main__':
    unittest.main()
