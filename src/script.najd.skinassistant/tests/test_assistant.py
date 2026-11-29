# -*- coding: utf-8 -*-
"""python3 -m unittest discover -s tests    (from the add-on folder; needs no Kodi)

Set NAJD_REAL_SKINS=/path/with/skin.arctic.fuse*/ folders to also run against real Arctic Fuse skins."""
import io
import json
import os
import shutil
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fakekodi import FakeKodi, make_context  # noqa: E402

J = json.dumps


def jload(path):
    with io.open(path, encoding='utf-8') as f:
        return json.load(f)


def read(path):
    with io.open(path, encoding='utf-8') as f:
        return f.read()


def write(path, text):
    d = os.path.dirname(path)
    if not os.path.isdir(d):
        os.makedirs(d)
    with io.open(path, 'w', encoding='utf-8') as f:
        f.write(text)


def build_af3(root):
    """A minimal skin with the same structure as Arctic Fuse 3."""
    write(os.path.join(root, 'addon.xml'), '''<?xml version="1.0" encoding="UTF-8"?>
<addon id="skin.arctic.fuse.3" name="Arctic Fuse 3" version="3.5.12">
  <requires>
    <import addon="xbmc.gui" version="5.18.0"/>
    <import addon="script.skinvariables" version="2.3.15"/>
    <import addon="plugin.video.themoviedb.helper" version="6.22.2"/>
    <import addon="resource.images.optional" version="1.0.0" optional="true"/>
  </requires>
  <extension point="xbmc.gui.skin"><res aspect="16:9" default="true" folder="1080i" width="1920" height="1080"/></extension>
</addon>''')
    write(os.path.join(root, '1080i', 'Includes.xml'), '''<includes>
  <include file="script-skinvariables-generator-includes-.xml" condition="String.IsEmpty(Skin.String(SkinVariables.SkinUser))"/>
  <include file="script-skinvariables-skinusers.xml" condition="!String.IsEmpty(Skin.String(SkinVariables.SkinUser))"/>
  <include file="Includes_Other.xml"/>
</includes>''')
    write(os.path.join(root, '1080i', 'Includes_Other.xml'), '<includes/>')
    write(os.path.join(root, '1080i', 'Home.xml'), '''<window><controls>
  <control type="image"><visible>Skin.HasSetting(Background.DisableVideo) | Skin.HasSetting(TMDbHelper.EnableBlur)</visible></control>
  <control type="image"><visible>Skin.HasSetting(Textboxes.DisableAutoscroll)</visible></control>
</controls></window>''')
    sc = os.path.join(root, 'shortcuts')
    write(os.path.join(sc, 'skinvariables-generator.json'), J({'folder': '1080i',
                                                               'output': 'script-skinvariables-generator-includes-{skinuser}.xml'}))
    write(os.path.join(sc, 'generator', 'data', 'base', 'w.xml'),
          '<c>{item_widget_style}==Poster {item_widget_style}==Landscape {item_widget_style}==Ranked '
          '{item_widget_limit} {item_disabled}!=True</c>')
    write(os.path.join(sc, 'skinvariables-shortcut-config.json'), J({'icons': {}}))
    write(os.path.join(sc, 'skinvariables-shortcut-hubs.json'), J([
        {'label': 'Movies', 'icon': '', 'path': '', 'target': '', 'window': '1101', 'slot': '01', 'disabled': ''},
        {'label': 'Shows', 'icon': '', 'path': '', 'target': '', 'window': '1102', 'slot': '02', 'disabled': ''},
        {'label': 'Custom', 'icon': '', 'path': '', 'target': '', 'window': '1104', 'slot': '04', 'disabled': 'True'},
    ]))
    write(os.path.join(sc, 'skinvariables-shortcut-homewidgets.json'), J([
        {'label': 'New Movies', 'path': 'special://skin/extras/playlists/NewMovies.xsp', 'target': 'videos'},
        {'label': 'Trending', 'path': 'plugin://plugin.video.themoviedb.helper/?info=trending&reload='
                                      '$INFO[Window(Home).Property(TMDbHelper.Widgets.Reload)]', 'target': 'videos'},
        {'label': 'Gone', 'path': 'plugin://plugin.video.gone/list', 'target': 'videos'},
        {'label': 'Empty path', 'path': '', 'target': 'videos'},
        {'label': 'Missing file', 'path': 'special://skin/extras/playlists/Nope.xsp', 'target': 'videos'},
    ]))
    write(os.path.join(sc, 'skinvariables-shortcut-1101widgets.json'), J([
        {'label': 'Recent', 'path': 'videodb://recentlyaddedmovies/', 'target': 'videos', 'widget_style': 'Poster'}]))
    write(os.path.join(sc, 'skinvariables-shortcut-1101submenu.json'), J([
        {'label': 'Titles', 'path': 'library://video/movies/titles.xml/', 'target': 'videos'}]))
    write(os.path.join(sc, 'presets', 'minimal', 'skinvariables-shortcut-homewidgets.json'), J([
        {'label': 'In progress', 'path': 'videodb://inprogresstvshows/', 'target': 'videos'}]))
    # appearance: colour schemes, palette, backgrounds, Kodi themes, settings catalogue, icons
    write(os.path.join(root, '1080i', 'Includes_Colours.xml'), '''<includes>
  <include name="Action_Scheme_Onclick_Aqua">
    <onclick>Skin.SetString(focuscolor.name,ff00b8d4)</onclick>
    <onclick condition="!$EXP[Exp_Blur]">Skin.SetString(Background.DialogImage,Green)</onclick>
    <onclick condition="$EXP[Exp_Blur]">Skin.SetString(Background.DialogImage,Adaptive)</onclick>
    <onclick>RunScript(plugin.video.themoviedb.helper,blur_image=$VAR[Image])</onclick>
  </include>
  <include name="Wizard">
    <include content="DialogSetupWizard_Colour_Preset"><param name="label">$LOCALIZE[31138]</param><param name="scheme">Aqua</param><param name="accent">ff00b8d4</param></include>
    <include content="DialogSetupWizard_Highlight"><param name="label">$LOCALIZE[31228]</param><param name="colour">ff00b8d4</param></include>
    <control type="button"><onclick>Skin.SetString(focuscolor.name,ff00b8d4)</onclick><onclick>Skin.SetString(focuscolor.name,fff4511e)</onclick></control>
    <control type="image"><texture>$INFO[Skin.String(Background.Image)]</texture></control>
  </include>
</includes>''')
    write(os.path.join(root, '1080i', 'Font.xml'),
          '<fonts><fontset id="Default"/><fontset id="Default (Unicode)" unicode="true"/></fonts>')
    write(os.path.join(root, 'colors', 'defaults.xml'), '<colors/>')
    write(os.path.join(root, 'colors', 'Dark Grey.xml'), '<colors/>')
    write(os.path.join(root, 'extras', 'backgrounds', 'blur', 'green_blur.jpg'), 'x')
    write(os.path.join(root, 'extras', 'backgrounds', 'holiday', 'icons', 'ball.jpg'), 'x')
    write(os.path.join(root, 'extras', 'icons', 'film.png'), 'x')
    write(os.path.join(root, 'extras', 'icons', 'rocket.png'), 'x')
    write(os.path.join(root, 'language', 'resource.language.ar_sa', 'strings.po'),
          'msgctxt "#31138"\nmsgid "Aqua"\nmsgstr "أكوا"\n\nmsgctxt "#31900"\nmsgid "Spotlight slide"\nmsgstr "انزلاق"\n')
    write(os.path.join(sc, 'skinvariables-skinsettings.json'), J({
        'categories': {'appearance': {'label': 'Look'}},
        'groups': {'g': {'label': 'Group', 'category': 'appearance'}},
        'settings': {
            'slide': {'label': '$LOCALIZE[31900]', 'control': 'radiobutton', 'group': 'g',
                      'selected': 'Skin.HasSetting(Spotlight.EnableSlide)',
                      'onclick': [{'action': 'Skin.ToggleSetting(Spotlight.EnableSlide)'}]},
            'tags': {'label': 'Tags style', 'control': 'button', 'group': 'g', 'onclick': [
                {'action': 'Skin.SetString(InfoTags.Style,Pill)', 'condition': 'String.IsEmpty(Skin.String(InfoTags.Style))'},
                {'action': 'Skin.SetString(InfoTags.Style,Text)', 'condition': 'Skin.String(InfoTags.Style,Pill)'},
                {'action': 'Skin.Reset(InfoTags.Style)', 'condition': 'Skin.String(InfoTags.Style,Text)'}]},
            'wizard': {'label': 'Wizard', 'control': 'button', 'group': 'g', 'onclick': [{'action': 'ActivateWindow(1130)'}]},
            'skinonly': {'label': 'Skin only', 'control': 'button', 'group': 'g',
                         'onclick': [{'action': 'Skin.Reset(X)', 'condition': '$EXP[Something]'}]},
        }}))
    write(os.path.join(root, 'extras', 'playlists', 'NewMovies.xsp'),
          '<smartplaylist type="movies"><name>New</name></smartplaylist>')


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.skin_dir = os.path.join(self.tmp, 'skin')
        self.profile = os.path.join(self.tmp, 'profile')
        os.makedirs(self.profile)
        build_af3(self.skin_dir)
        self.fk = FakeKodi(self.skin_dir, self.profile, 'skin.arctic.fuse.3')
        self.fk.addons.update({'script.skinvariables': {'version': '2.3.15'},
                               'plugin.video.themoviedb.helper': {'version': '6.22.2'}})
        self.fk.directories['videodb://recentlyaddedmovies/'] = ['a', 'b', 'c']
        self.fk.directories['videodb://inprogresstvshows/'] = []
        self.ctx = make_context(self.fk, {'widget_timeout': '1'})

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def make_generated(self, text='<includes></includes>'):
        write(os.path.join(self.skin_dir, '1080i', 'script-skinvariables-generator-includes-.xml'), text)

    def scan(self, only=None):
        from resources.lib.diagnostics.engine import DiagnosticEngine
        self.ctx.reset_skin()
        return DiagnosticEngine(self.ctx).run(only=only)

    def codes(self, issues):
        return sorted(i.code for i in issues)

    def user_file(self, name):
        return os.path.join(self.profile, 'addon_data', 'script.skinvariables', 'nodes', 'skin.arctic.fuse.3',
                            'skinvariables-shortcut-%s.json' % name)


# ------------------------------------------------------------------ core
class BackupTest(Base):
    def test_snapshot_restore_and_created_file_is_parked_not_deleted(self):
        from resources.lib.core.backup import BackupManager
        bm = BackupManager(os.path.join(self.tmp, 'b'))
        a, b = os.path.join(self.tmp, 'a.json'), os.path.join(self.tmp, 'new.json')
        write(a, 'v1')
        sid = bm.snapshot([a, b], 'test')
        write(a, 'v2')
        write(b, 'created later')
        self.assertEqual(bm.verify(sid), [])
        safety = bm.restore(sid)
        self.assertEqual(read(a), 'v1')
        self.assertFalse(os.path.exists(b))
        parked = os.path.join(self.tmp, 'b', safety, 'created-new.json')
        self.assertEqual(read(parked), 'created later')
        bm.restore(safety)                       # the restore itself can be undone
        self.assertEqual(read(a), 'v2')

    def test_damaged_snapshot_is_refused(self):
        from resources.lib.core.backup import BackupManager, BackupError
        bm = BackupManager(os.path.join(self.tmp, 'b'))
        a = os.path.join(self.tmp, 'a.json')
        write(a, 'v1')
        sid = bm.snapshot([a], 'x')
        write(os.path.join(self.tmp, 'b', sid, '000.bin'), 'tampered')
        self.assertTrue(bm.verify(sid))
        self.assertRaises(BackupError, bm.restore, sid)

    def test_prune_keeps_limit(self):
        from resources.lib.core.backup import BackupManager
        bm = BackupManager(os.path.join(self.tmp, 'b'), keep=3)
        a = os.path.join(self.tmp, 'a')
        write(a, '1')
        for _ in range(6):
            bm.snapshot([a], 'x')
        self.assertEqual(len(bm.list()), 3)

    def test_atomic_write_refuses_invalid_json(self):
        from resources.lib.core import safeio
        p = os.path.join(self.tmp, 'm.json')
        write(p, '[1]')
        self.assertRaises(safeio.ValidationError, safeio.atomic_write, p, '[1,', safeio.validate_json_text)
        self.assertEqual(read(p), '[1]')
        self.assertFalse(os.path.exists(p + '.najd-tmp'))


# ------------------------------------------------------------------ skin adapter
class SkinTest(Base):
    def test_detect_and_capabilities(self):
        skin = self.ctx.skin
        self.assertEqual(skin.family, 'arctic_fuse_3')
        names = [r.name for r in skin.menus()]
        self.assertEqual(names[0], 'hubs')
        for n in ('homewidgets', '1101widgets', '1101submenu', '1102widgets', '1102submenu'):
            self.assertIn(n, names)
        self.assertNotIn('config', names)
        self.assertEqual(skin.widget_styles(), ['Landscape', 'Poster', 'Ranked'])
        self.assertTrue(skin.supports_widget_limit() and skin.supports_disabled())
        self.assertEqual([p[0] for p in skin.presets()], ['minimal'])
        self.assertEqual(sorted(k for k, _v, _t in skin.light_settings()),
                         ['Background.DisableVideo', 'TMDbHelper.EnableBlur', 'Textboxes.DisableAutoscroll'])
        self.assertEqual(skin.menu_title('1101widgets'), 'ودجات: Movies')
        # skin strings come from the skin's own language file, Kodi's API cannot see them
        self.assertEqual(self.ctx.kodi.localize('$LOCALIZE[31138] / PVR'), 'أكوا / PVR')

    def test_skin_user_changes_folder(self):
        self.fk.skin_strings['SkinVariables.SkinUser'] = 'ali'
        skin = self.ctx.skin
        self.assertTrue(skin.nodes_dir.endswith(os.path.join('nodes', 'skin.arctic.fuse.3-ali')))
        self.assertEqual(skin.generated_files()[0][0], 'script-skinvariables-generator-includes-ali.xml')

    def test_unknown_skin_is_generic(self):
        from resources.lib.skins.registry import adapter_for
        from resources.lib.core.kodi import Kodi
        a = adapter_for(Kodi(), 'skin.other.svars')      # unknown id, but built on skinvariables
        self.assertEqual(a.family, 'skinvariables')
        self.assertTrue(a.menus())
        self.fk.skin_dir = os.path.join(self.tmp, 'estuary')
        write(os.path.join(self.fk.skin_dir, 'addon.xml'), '<addon id="skin.estuary" name="Estuary" version="4"/>')
        a = adapter_for(Kodi(), 'skin.estuary')
        self.assertFalse(a.supports_menus)
        self.assertEqual(a.menus(), [])


# ------------------------------------------------------------------ diagnostics
class DiagnosticsTest(Base):
    def test_fresh_skin_reports_missing_home_file_and_widget_problems(self):
        issues = self.scan()
        codes = self.codes(issues)
        self.assertIn('gen_missing', codes)
        gm = [i for i in issues if i.code == 'gen_missing'][0]
        self.assertEqual((gm.severity, gm.fix, gm.auto_safe), ('critical', 'rebuild_home', True))
        self.assertIn('addon_missing', codes)            # plugin.video.gone
        self.assertIn('widget_nopath', codes)
        self.assertIn('widget_file_missing', codes)
        self.assertNotIn('xml_include_missing', codes)   # skinusers include is conditional on a skin user
        self.assertNotIn('hub_empty', codes)             # hubs ship empty by design
        self.assertNotIn('dep_missing', codes)           # optional dependency not installed is fine
        self.assertEqual(issues[0].severity, 'critical')

    def test_generated_file_ok_then_broken_then_partial(self):
        self.make_generated()
        self.assertNotIn('gen_missing', self.codes(self.scan(only=('generated',))))
        self.make_generated('<includes><broken></includes>')
        self.assertEqual(self.codes(self.scan(only=('generated',))), ['gen_broken'])
        self.make_generated('<includes><include file="script-x-kodiprofile-abc.xml"/></includes>')
        self.assertEqual(self.codes(self.scan(only=('generated',))), ['gen_partial'])

    def test_dependencies(self):
        self.fk.addons['script.skinvariables']['enabled'] = False
        self.fk.addons['plugin.video.themoviedb.helper']['version'] = '6.1.0'
        issues = self.scan(only=('dependencies',))
        by = dict((i.code, i) for i in issues)
        self.assertEqual(by['dep_disabled'].severity, 'critical')
        self.assertTrue(by['dep_disabled'].auto_safe)
        self.assertIn('dep_old', by)

    def test_corrupt_user_menu(self):
        write(self.user_file('hubs'), '[{"label": "x",')
        issues = self.scan(only=('menus',))
        mc = [i for i in issues if i.code == 'menu_corrupt'][0]
        self.assertEqual((mc.severity, mc.fix), ('critical', 'reset_menu'))

    def test_main_menu_all_hidden(self):
        write(self.user_file('hubs'), J([{'label': 'A', 'window': '1101', 'disabled': 'True'}]))
        self.assertIn('menu_main_empty', self.codes(self.scan(only=('menus',))))

    def test_user_emptied_hub(self):
        write(self.user_file('1102widgets'), J([]))
        self.assertIn('hub_empty', self.codes(self.scan(only=('menus',))))

    def test_xml_broken_and_missing_include(self):
        write(os.path.join(self.skin_dir, '1080i', 'Home.xml'), '<window><controls></window>')
        write(os.path.join(self.skin_dir, '1080i', 'Includes_Other.xml'), '<includes><include file="Gone.xml"/></includes>')
        codes = self.codes(self.scan(only=('xml',)))
        self.assertIn('xml_broken', codes)
        self.assertIn('xml_include_missing', codes)

    def test_log_analysis(self):
        from resources.lib.diagnostics import logscan
        lines = [
            '2026-11-29 10:00:00.000 T:1   error <general>: Skin has invalid include: Widget_Row_X',
            '2026-11-29 10:00:00.000 T:1   error <general>: CGUIMediaWindow::GetDirectory(plugin://plugin.video.a/?x=1&api_key=SECRET) - failed',
            '2026-11-29 10:00:01.000 T:1   error <general>: EXCEPTION Thrown (PythonToCppException) : -->Python callback/script returned the following error<--',
            '2026-11-29 10:00:01.000 T:1   error <general>:   File "/storage/.kodi/addons/plugin.video.a/main.py", line 3, in <module>',
            '2026-11-29 10:00:01.000 T:1   error <general>: Previous line repeats 3 times.',
            '2026-11-29 10:00:02.000 T:1    info <general>: all fine',
        ]
        r = logscan.scan(lines)
        self.assertEqual(r['includes'], {'Widget_Row_X': 1})
        self.assertEqual(r['python'], {'plugin.video.a': 1})
        self.assertEqual(len(r['dirs']), 1)
        self.assertNotIn('SECRET', list(r['dirs'])[0])
        write(os.path.join(self.profile, 'kodi.log'), '\n'.join(lines))
        codes = self.codes(self.scan(only=('log',)))
        self.assertIn('log_includes', codes)
        self.assertIn('log_dirs', codes)

    def test_performance(self):
        self.fk.settings['debug.showloginfo'] = True
        issues = self.scan(only=('performance',))
        self.assertEqual(self.codes(issues), ['debug_logging'])
        self.fk.skin_bools.add('TMDbHelper.EnableBlur')
        self.assertIn('heavy_setting', self.codes(self.scan(only=('performance',))))

    def test_a_crashing_check_does_not_hide_others(self):
        from resources.lib.diagnostics import checks as C
        orig = C.ALL_CHECKS
        C.ALL_CHECKS = (('boom', lambda s: 1 / 0),) + orig
        try:
            issues = self.scan()
        finally:
            C.ALL_CHECKS = orig
        self.assertIn('gen_missing', self.codes(issues))


# ------------------------------------------------------------------ repairs
class RepairTest(Base):
    def issue(self, code, only):
        return [i for i in self.scan(only=only) if i.code == code][0]

    def test_enable_addon(self):
        from resources.lib.repair.engine import RepairEngine
        self.fk.addons['script.skinvariables']['enabled'] = False
        ok, _ = RepairEngine(self.ctx).apply(self.issue('dep_disabled', ('dependencies',)))
        self.assertTrue(ok)
        self.assertTrue(self.fk.addons['script.skinvariables']['enabled'])
        self.assertEqual(self.ctx.changes.entries()[0]['action'], 'enable_addon')

    def test_reset_corrupt_menu_keeps_copy(self):
        from resources.lib.repair.engine import RepairEngine
        write(self.user_file('hubs'), '[broken')
        ok, msg = RepairEngine(self.ctx).apply(self.issue('menu_corrupt', ('menus',)))
        self.assertTrue(ok, msg)
        self.assertFalse(os.path.exists(self.user_file('hubs')))
        sid = self.ctx.backups.list()[0]['id']
        self.assertEqual(self.ctx.backups.verify(sid), [])
        self.assertIn('RunScript(script.skinvariables,action=buildtemplate,force)', self.fk.builtins)
        self.ctx.backups.restore(sid)
        self.assertEqual(read(self.user_file('hubs')), '[broken')

    def test_restore_menu_from_last_good_backup(self):
        from resources.lib.repair.engine import RepairEngine
        good = [{'label': 'Good', 'window': '1101', 'guid': 'guid-1'}]
        write(self.user_file('hubs'), J(good))
        self.ctx.backups.snapshot([self.user_file('hubs')], 'before')
        write(self.user_file('hubs'), '[broken')
        it = self.issue('menu_corrupt', ('menus',))
        self.assertEqual(it.fix, 'restore_menu')
        ok, _ = RepairEngine(self.ctx).apply(it)
        self.assertTrue(ok)
        self.assertEqual(jload(self.user_file('hubs')), good)

    def test_hide_widget_and_rebuild_once(self):
        from resources.lib.repair.engine import RepairEngine
        self.fk.props['SkinVariables.ShortcutsNode.skin.arctic.fuse.3-skinvariables-shortcut-homewidgets.json'] = 'old'
        issues = [i for i in self.scan(only=('widgets',)) if i.code in ('widget_nopath', 'widget_file_missing')]
        self.assertEqual(len(issues), 2)
        res = RepairEngine(self.ctx).apply_many(issues)
        self.assertTrue(all(ok for _i, ok, _m in res))
        data = jload(self.user_file('homewidgets'))
        hidden = [w['label'] for w in data if w.get('disabled') == 'True']
        self.assertEqual(sorted(hidden), ['Empty path', 'Missing file'])
        self.assertEqual(self.fk.builtins.count('RunScript(script.skinvariables,action=buildtemplate,force)'), 1)
        # skinvariables' cached copy was dropped so its editor cannot write the old menu back
        self.assertNotIn('SkinVariables.ShortcutsNode.skin.arctic.fuse.3-skinvariables-shortcut-homewidgets.json',
                         self.fk.props)
        self.assertNotIn('widget_nopath', self.codes(self.scan(only=('widgets',))))

    def test_rebuild_refused_when_skinvariables_disabled(self):
        from resources.lib.repair.engine import RepairEngine
        self.fk.addons['script.skinvariables']['enabled'] = False
        ok, msg = RepairEngine(self.ctx).apply(self.issue('gen_missing', ('generated',)))
        self.assertFalse(ok)
        self.assertFalse(self.ctx.changes.entries()[0]['ok'])


# ------------------------------------------------------------------ widgets
class WidgetTest(Base):
    def widgets(self):
        from resources.lib.widgets.inspector import collect
        return dict((w.item['label'], w) for w in collect(self.ctx.skin))

    def test_statuses(self):
        from resources.lib.widgets.inspector import Inspector
        ws = self.widgets()
        ins = Inspector(self.ctx)
        self.fk.directories['plugin://plugin.video.themoviedb.helper/?info=trending&reload='] = ['x'] * 7
        self.assertEqual(ins.test(ws['Trending'])['count'], 7)          # $INFO resolved to ''
        self.assertEqual(ins.test(ws['Recent'])['status'], 'ok')
        self.assertEqual(ins.test(ws['Gone'])['status'], 'addon_missing')
        self.assertEqual(ins.test(ws['Empty path'])['status'], 'no_path')
        self.assertEqual(ins.test(ws['Missing file'])['status'], 'file_missing')
        self.fk.directories['special://skin/extras/playlists/NewMovies.xsp'] = []
        self.assertEqual(ins.test(ws['New Movies'])['status'], 'empty')   # empty is not broken
        self.fk.directories['special://skin/extras/playlists/NewMovies.xsp'] = 'slow'
        self.assertEqual(ins.test(ws['New Movies'], timeout=0.3)['status'], 'timeout')
        self.fk.directories['special://skin/extras/playlists/NewMovies.xsp'] = RuntimeError('boom')
        self.assertEqual(ins.test(ws['New Movies'])['status'], 'error')

    def test_disabled_addon_and_dynamic(self):
        from resources.lib.widgets.inspector import Inspector, Widget
        self.fk.addons['plugin.video.themoviedb.helper']['enabled'] = False
        ws = self.widgets()
        self.assertEqual(Inspector(self.ctx).test(ws['Trending'])['status'], 'addon_disabled')
        ref = ws['Recent'].ref
        w = Widget(ref, (0,), {'path': 'plugin://x/$VAR[Path]'}, None)
        self.fk.addons['x'] = {}
        self.assertEqual(Inspector(self.ctx).test(w)['status'], 'dynamic')

    def test_activatewindow_unwrapped(self):
        from resources.lib.widgets.inspector import Widget
        w = Widget(None, (0,), {'path': 'ActivateWindow(Videos,"videodb://movies/titles/",return)'}, None)
        self.assertEqual(w.path, 'videodb://movies/titles/')

    def test_test_all_stops_on_playback_and_persists(self):
        from resources.lib.widgets.inspector import Inspector
        ins = Inspector(self.ctx)
        self.fk.playing = True
        self.assertEqual(ins.test_all(list(self.widgets().values())), {})
        self.fk.playing = False
        res = ins.test_all(list(self.widgets().values()))
        self.assertEqual(res['videodb://recentlyaddedmovies/']['status'], 'ok')
        self.assertEqual(Inspector(self.ctx).results.get('videodb://recentlyaddedmovies/')['count'], 3)


# ------------------------------------------------------------------ menus
class MenuTest(Base):
    def ref(self, name):
        return [r for r in self.ctx.skin.menus() if r.name == name][0]

    def test_editor_ops_preview_and_save(self):
        from resources.lib.menus.model import MenuEditor
        ed = MenuEditor(self.ctx, self.ref('homewidgets'))
        self.assertFalse(ed.dirty)
        ed.move((1,), -1)
        ed.set((0,), 'widget_style', 'Poster')
        ed.set((0,), 'widget_limit', '20')
        ed.set_disabled((4,), True)
        loc = ed.add(None, None, {'label': 'Added', 'path': 'videodb://inprogresstvshows/', 'target': 'videos'})
        self.assertEqual(loc, (5,))
        ed.remove((3,))
        self.assertTrue(ed.dirty)
        text = ed.preview()
        self.assertIn('Added', text)
        self.assertIn('Poster', text)
        sid = ed.save()
        self.assertTrue(sid)
        data = jload(self.user_file('homewidgets'))
        self.assertEqual([d['label'] for d in data], ['Trending', 'New Movies', 'Gone', 'Missing file', 'Added'])
        self.assertEqual(data[0]['widget_limit'], '20')
        self.assertEqual(data[3]['disabled'], 'True')
        self.assertTrue(data[4]['guid'].startswith('guid-'))
        # the backup records that the user file did not exist before
        self.assertFalse(self.ctx.backups.manifest(sid)['files'][0]['existed'])

    def test_nested_widgets_af2_style(self):
        from resources.lib.menus.model import MenuEditor, Menu
        write(self.user_file('hubs'), J([{'label': 'Home', 'window': '1101',
                                          'widgets': [{'label': 'W1', 'path': 'a'}, {'label': 'W2', 'path': 'b'}],
                                          'submenu': [{'label': 'S1', 'path': 'c'}]}]))
        ref = self.ref('hubs')
        self.assertEqual([l for l, _w, _p in Menu(ref).widgets()], [(0, 'widgets', 0), (0, 'widgets', 1)])
        ed = MenuEditor(self.ctx, ref)
        ed.move((0, 'widgets', 1), -1)
        ed.add((0,), 'submenu', {'label': 'S2', 'path': 'd'})
        ed.save()
        data = jload(self.user_file('hubs'))
        self.assertEqual([w['label'] for w in data[0]['widgets']], ['W2', 'W1'])
        self.assertEqual([w['label'] for w in data[0]['submenu']], ['S1', 'S2'])


# ------------------------------------------------------------------ ux
class UxTest(Base):
    def test_presets_apply_and_undo(self):
        from resources.lib.ux.presets import SkinSettings, profiles
        ps = dict((p[0], p) for p in profiles(self.ctx))
        self.fk.skin_bools.add('TMDbHelper.EnableBlur')
        ss = SkinSettings(self.ctx)
        changed = ss.apply(ps['light'][3], 'light') + ss.apply_kodi(ps['light'][4], 'light')
        self.assertIn('Background.DisableVideo', self.fk.skin_bools)
        self.assertNotIn('TMDbHelper.EnableBlur', self.fk.skin_bools)
        self.assertFalse(self.fk.settings['lookandfeel.enablerssfeeds'])
        self.assertTrue(changed)
        ss.apply_kodi(ps['tv_large'][4], 'tv')
        self.assertEqual(self.fk.settings['lookandfeel.skinzoom'], 10)
        ss.undo_all()
        self.assertNotIn('Background.DisableVideo', self.fk.skin_bools)
        self.assertIn('TMDbHelper.EnableBlur', self.fk.skin_bools)
        self.assertEqual(self.fk.settings['lookandfeel.skinzoom'], 0)
        self.assertTrue(self.fk.settings['lookandfeel.enablerssfeeds'])

    def test_saved_file_names_are_ascii(self):
        # some Kodi systems run Python with an ASCII file-system encoding (found on a real Kodi 20)
        from resources.lib.ux.layouts import Layouts
        from resources.lib.ux.skinoptions import Looks
        Layouts(self.ctx).save('قبل الثيم «نجد» 16:29')
        Looks(self.ctx).save('مظهر السهرة')
        Looks(self.ctx).save('مظهر السهرة')           # same name replaces, does not duplicate
        names = os.listdir(Layouts(self.ctx).root) + os.listdir(Looks(self.ctx).root)
        self.assertEqual(len(names), 2)
        self.assertTrue(all(n.encode('ascii') for n in names))
        self.assertEqual(Looks(self.ctx).list()[0]['name'], 'مظهر السهرة')
        self.assertEqual(Layouts(self.ctx).list()[0]['name'], 'قبل الثيم «نجد» 16:29')

    def test_settings_missing_from_skin_are_never_touched(self):
        from resources.lib.ux.presets import SkinSettings
        self.assertEqual(SkinSettings(self.ctx).apply([('Not.In.Skin', True)], 'x'), [])
        self.assertEqual(self.fk.builtins, [])

    def test_layouts_save_apply_and_skin_preset(self):
        from resources.lib.ux.layouts import Layouts
        lay = Layouts(self.ctx)
        lay.save('mine')
        write(self.user_file('homewidgets'), J([{'label': 'Changed'}]))
        m = lay.list()[0]
        self.assertEqual(m['name'], 'mine')
        sid = lay.apply_folder(m['folder'], 'mine')
        self.assertEqual(jload(self.user_file('homewidgets'))[0]['label'], 'New Movies')
        self.ctx.backups.restore(sid)
        self.assertEqual(jload(self.user_file('homewidgets'))[0]['label'], 'Changed')
        title, folder = self.ctx.skin.presets()[0]
        lay.apply_folder(folder, title)
        self.assertEqual(jload(self.user_file('homewidgets'))[0]['label'], 'In progress')


# ------------------------------------------------------------------ appearance
class AppearanceTest(Base):
    def opts(self):
        from resources.lib.ux.skinoptions import SkinOptions
        return SkinOptions(self.ctx)

    def test_discovery(self):
        o = self.opts()
        cols = o.colour_settings()
        self.assertEqual([c[0] for c in cols], ['focuscolor.name'])
        self.assertEqual(cols[0][2], [('#00B8D4', 'ff00b8d4'), ('#F4511E', 'fff4511e')])
        (label, accent, actions), = o.schemes()
        self.assertEqual((label, accent), ('أكوا', 'ff00b8d4'))
        # default branch kept, optional-feature branch and $VAR command dropped
        self.assertEqual(actions, ['Skin.SetString(focuscolor.name,ff00b8d4)',
                                   'Skin.SetString(Background.DialogImage,Green)'])
        self.assertEqual(o.backgrounds(), [('أخضر (ضبابي)', 'special://skin/extras/backgrounds/blur/green_blur.jpg')])
        looks = dict((s, v) for s, _t, v in o.kodi_looks())
        self.assertEqual(looks['lookandfeel.skincolors'], [('الافتراضي', 'SKINDEFAULT'), ('Dark Grey', 'Dark Grey')])
        self.assertEqual(len(looks['lookandfeel.font']), 2)
        (title, items), = o.catalog()
        self.assertEqual(title, 'Look')
        self.assertEqual([i.label for i in items], ['انزلاق', 'Tags style', 'Wizard'])     # skin-only item dropped
        self.assertEqual(items[0].toggle, 'Spotlight.EnableSlide')
        self.assertEqual(items[1].string_setting, 'InfoTags.Style')
        self.assertTrue(items[2].opens_window)

    def test_cycle_setting_evaluates_conditions_before_running(self):
        o = self.opts()
        tags = o.catalog()[0][1][1]
        self.assertEqual(o.commands_for(tags), ['Skin.SetString(InfoTags.Style,Pill)'])
        self.fk.skin_strings['InfoTags.Style'] = 'Pill'
        self.assertEqual(o.commands_for(tags), ['Skin.SetString(InfoTags.Style,Text)'])

    def test_colour_change_and_full_undo(self):
        from resources.lib.ux.skinoptions import LookChanger, undo_looks
        self.fk.skin_strings['focuscolor.name'] = 'ff0091ea'
        LookChanger(self.ctx).run(['Skin.SetString(focuscolor.name,ffe9b949)', 'Skin.SetBool(RevertSelectedText)',
                                   'RunScript(x,$VAR[y])'], 'test')
        self.assertEqual(self.fk.skin_strings['focuscolor.name'], 'ffe9b949')
        self.assertNotIn('RunScript(x,$VAR[y])', self.fk.builtins)
        LookChanger(self.ctx).run(['Skin.SetString(focuscolor.name,ff111111)'], 'again')
        self.assertEqual(undo_looks(self.ctx), 2)
        self.assertEqual(self.fk.skin_strings['focuscolor.name'], 'ff0091ea')     # the value before the first change
        self.assertNotIn('RevertSelectedText', self.fk.skin_bools)

    def test_save_and_apply_whole_look(self):
        from resources.lib.ux.skinoptions import Looks
        self.fk.skin_bools.add('Spotlight.EnableSlide')
        self.fk.skin_strings['Background.Image'] = 'special://skin/a.jpg'
        self.fk.settings['lookandfeel.skinzoom'] = 6
        look = Looks(self.ctx).save('mine')
        self.assertIn('Spotlight.EnableSlide', look['bools'])
        self.fk.skin_bools.clear()
        self.fk.skin_strings['Background.Image'] = 'special://skin/b.jpg'
        self.fk.settings['lookandfeel.skinzoom'] = 0
        Looks(self.ctx).apply(Looks(self.ctx).list()[0])
        self.assertIn('Spotlight.EnableSlide', self.fk.skin_bools)
        self.assertEqual(self.fk.skin_strings['Background.Image'], 'special://skin/a.jpg')
        self.assertEqual(self.fk.settings['lookandfeel.skinzoom'], 6)


# ------------------------------------------------------------------ ready sections and themes
class SectionsTest(Base):
    def builder(self):
        from resources.lib.ux.sections import SectionBuilder
        return SectionBuilder(self.ctx)

    def test_discover_paths(self):
        from resources.lib.ux.sections import SECTIONS
        ko = SECTIONS['korean'][2][0]['path']
        self.assertTrue(ko.startswith('plugin://plugin.video.themoviedb.helper/?info=discover&tmdb_type=tv&'))
        self.assertIn('with_original_language=ko', ko)
        self.assertIn('with_id=True', ko)
        self.assertIn('reload=$INFO[Window(Home).Property(TMDbHelper.Widgets.Reload)]', ko)
        kids = [w['path'] for w in SECTIONS['kids'][2] if '10751|16' in w['path']]
        self.assertTrue(kids and all('with_separator=OR' in p for p in kids))
        self.assertIn('with_origin_country=SA|AE|KW|QA|BH|OM', SECTIONS['gulf'][2][0]['path'])
        new_tv = [w for w in SECTIONS['turkish'][2] if 'first_air_date.desc' in w['path']]
        self.assertIn('first_air_date.lte=t-0', new_tv[0]['path'])
        for sid, (title, icons, widgets, _n) in SECTIONS.items():
            self.assertTrue(title and icons and widgets, sid)

    def test_rows_on_home(self):
        b = self.builder()
        eds = b.add_sections(['korean', 'anime'], 'rows')
        eds[0].save()
        data = jload(self.user_file('homewidgets'))
        added = data[5:]
        self.assertEqual(len(added), 6)
        self.assertTrue(added[0]['label'].startswith('كوري'))
        self.assertTrue(all(w.get('widget_style') in (None, 'Poster', 'Landscape') for w in added))

    def test_af3_new_hub_uses_free_slot(self):
        b = self.builder()
        self.assertEqual(b.free_slots(), 1)
        self.assertRaises(ValueError, b.add_sections, ['korean', 'anime'])
        for e in b.add_sections(['turkish']):
            e.save()
        hub = [h for h in jload(self.user_file('hubs')) if h['window'] == '1104'][0]
        self.assertEqual((hub['label'], hub['disabled']), ('تركي', ''))
        self.assertTrue(any('with_original_language=tr' in w['path'] for w in jload(self.user_file('1104widgets'))))
        sub = self.user_file('1104submenu')
        self.assertTrue(not os.path.exists(sub) or jload(sub) == [])     # already empty: nothing to write

    def test_theme_replaces_hubs_and_colours(self):
        from resources.lib.ui.customize import ThemesView
        from resources.lib.ui.controller import Controller
        d, host = FakeDialogs(), FakeHost()
        c = Controller(self.ctx, d, host, '')
        c.goto('customize')
        d.answers = [True, False]             # confirm, rebuild later
        ThemesView(c).apply('simple')
        hubs = jload(self.user_file('hubs'))
        self.assertEqual([h['label'] for h in hubs], ['أفلام', 'مسلسلات', 'عربي'])
        self.assertTrue(all(h['disabled'] == '' for h in hubs))
        self.assertEqual([h['window'] for h in hubs], ['1101', '1102', '1104'])
        self.assertTrue(all(w.get('widget_style') == 'Landscape' for w in jload(self.user_file('1102widgets'))))
        self.assertEqual(self.fk.skin_strings['focuscolor.name'], 'ffb0bec5')
        from resources.lib.ux.layouts import Layouts
        self.assertTrue(Layouts(self.ctx).list()[0]['name'].startswith('قبل الثيم'))

    def test_theme_too_big_and_offline(self):
        b = self.builder()
        self.assertRaises(ValueError, b.theme_editors, 'najd')      # 6 sections, the fixture has 3 slots
        self.fk.addons['plugin.video.themoviedb.helper']['enabled'] = False
        b = self.builder()
        self.assertFalse(b.available('korean'))
        eds = b.theme_editors('offline')
        widgets = [e for e in eds if e.ref.name == '1101widgets'][0].items
        # only sources that exist: the fixture skin has none of the playlists, so the videodb nodes remain
        self.assertEqual([w['path'] for w in widgets], ['videodb://recentlyaddedmovies/'])


# ------------------------------------------------------------------ theme studio
class StudioTest(Base):
    def studio(self):
        from resources.lib.ux.studio import ThemeStudio
        return ThemeStudio(self.ctx)

    def test_options_come_from_the_skin(self):
        st = self.studio()
        keys = [o.key for o in st.options]
        for k in ('scheme', 'accent', 'background', 'dialog', 'bool:TMDbHelper.EnableBlur', 'bool:Background.DisableVideo',
                  'widget_style', 'zoom', 'kodi:lookandfeel.skincolors', 'kodi:lookandfeel.font'):
            self.assertIn(k, keys)
        # values the skin itself assigns: Green (default branch) and Adaptive (its blur branch)
        self.assertEqual([v[0] for v in st.option('dialog').values], ['الافتراضي', 'أخضر', 'تلقائي (حسب الصورة)'])
        self.assertEqual(st.option('widget_style').mode, 'later')

    def test_live_change_then_cancel_restores(self):
        self.fk.skin_strings['focuscolor.name'] = 'ff0091ea'
        st = self.studio()
        acc = st.option('accent')
        self.assertEqual(acc.payload, 'ff0091ea')                   # starts on the current colour
        st.step(acc, 1)
        self.assertNotEqual(self.fk.skin_strings.get('focuscolor.name'), 'ff0091ea')   # applied immediately
        st.choose(st.option('background'), 1)
        self.assertEqual(self.fk.skin_strings['Background.Image'], 'special://skin/extras/backgrounds/blur/green_blur.jpg')
        st.choose(st.option('bool:TMDbHelper.EnableBlur'), 1)
        self.assertIn('TMDbHelper.EnableBlur', self.fk.skin_bools)
        self.assertTrue(st.dirty)
        st.cancel()
        self.assertEqual(self.fk.skin_strings['focuscolor.name'], 'ff0091ea')
        self.assertNotIn('Background.Image', self.fk.skin_strings)
        self.assertNotIn('TMDbHelper.EnableBlur', self.fk.skin_bools)
        self.assertFalse(st.dirty)

    def test_scheme_updates_other_rows(self):
        st = self.studio()
        st.choose(st.option('scheme'), 1)
        self.assertEqual(self.fk.skin_strings['focuscolor.name'], 'ff00b8d4')
        self.assertEqual(st.option('accent').payload, 'ff00b8d4')
        self.assertEqual(st.option('dialog').payload, 'Green')

    def test_deferred_options_wait_for_apply(self):
        st = self.studio()
        st.choose(st.option('zoom'), st.option('zoom').values.index(next(v for v in st.option('zoom').values if v[1] == 8)))
        ws = st.option('widget_style')
        st.choose(ws, [v[1] for v in ws.values].index('Ranked'))
        self.assertEqual(self.fk.settings['lookandfeel.skinzoom'], 0)
        self.assertFalse(os.path.exists(self.user_file('homewidgets')))
        self.assertEqual(len(st.pending()), 2)
        res = st.apply()
        self.assertEqual(self.fk.settings['lookandfeel.skinzoom'], 8)
        self.assertTrue(res['rebuild'] and res['reload'])
        self.assertTrue(all(w['widget_style'] == 'Ranked' for w in jload(self.user_file('homewidgets'))))
        self.assertFalse(st.dirty)

    def test_window_with_remote(self):
        import xbmcgui
        from resources.lib.ui import studio as S
        d = FakeDialogs()
        w = S.StudioWindow('najd-studio.xml', '', ctx=self.ctx, dialogs=d)
        w.onInit()
        lst = w.getControl(S.LIST)
        self.assertEqual(w.rows[lst.getSelectedPosition()][2].key, 'scheme')     # first row after the header
        acc = next(i for i, r in enumerate(w.rows) if r[0] == 'option' and r[2].key == 'accent')
        lst.selectItem(acc)
        w.onAction(xbmcgui.Action(S.ACTION_LEFT))
        changed = self.fk.skin_strings.get('focuscolor.name')
        self.assertTrue(changed)
        self.assertEqual(w.getProperty('Najd.Changes'), '1')
        d.answers = [1]                                                           # Back -> cancel and leave
        w.onAction(xbmcgui.Action(10))
        self.assertTrue(w.closing)
        self.assertNotIn('focuscolor.name', self.fk.skin_strings)

    def test_open_studio_shows_home_and_rebuilds_after(self):
        from resources.lib.ui import studio as S

        class W(S.StudioWindow):
            def doModal(self):
                self.onInit()
                ws = self.studio.option('widget_style')
                self.studio.choose(ws, 1)
                self.do_apply()

        class Addon(object):
            def getAddonInfo(self, k):
                return ''
        orig = S.StudioWindow
        S.StudioWindow = W
        try:
            S.open_studio(self.ctx, Addon(), FakeDialogs())
        finally:
            S.StudioWindow = orig
        self.assertEqual(self.fk.builtins[0], 'ActivateWindow(home)')
        self.assertIn('RunScript(script.skinvariables,action=buildtemplate,force)', self.fk.builtins)


# ------------------------------------------------------------------ «تلفزيون»
class TvThemeTest(Base):
    def test_apps_row_follows_the_users_choice(self):
        from resources.lib.ux.apps import Apps, installed
        self.fk.addons.update({'plugin.video.b': {'plugin': True, 'name': 'Beta'},
                               'plugin.video.a': {'plugin': True, 'name': 'Alpha'},
                               'plugin.video.off': {'plugin': True, 'enabled': False}})
        self.assertEqual([a[0] for a in installed(self.ctx.kodi)], ['plugin.video.a', 'plugin.video.b'])
        apps = Apps(self.ctx)
        self.assertEqual([a[1] for a in apps.listing()], ['Alpha', 'Beta'])        # nothing chosen: all of them
        apps.save(['plugin.video.b', 'plugin.video.gone', 'plugin.video.a'])
        self.assertEqual([a[1] for a in apps.listing()], ['Beta', 'Alpha'])        # user order, missing left out
        self.assertTrue(self.fk.props.get('NajdApps.Reload'))

    def test_theme_pages(self):
        from resources.lib.ux.sections import SectionBuilder
        write(os.path.join(self.skin_dir, 'extras', 'playlists', 'RecentEpisodes.xsp'), '<smartplaylist/>')
        b = SectionBuilder(self.ctx)
        eds = b.theme_editors('tv_home')
        for e in eds:
            e.save()
        hubs = jload(self.user_file('hubs'))
        self.assertEqual([h['label'] for h in hubs if h.get('disabled') != 'True'], ['مسلسلات', 'أفلام'])
        series = [w['label'] for w in jload(self.user_file('1101widgets'))]
        self.assertEqual(series, ['سجل المسلسلات', 'الأشهر هذا الأسبوع', 'الأشهر هذا الشهر'])
        home = jload(self.user_file('homewidgets'))
        self.assertEqual(len(home), 1)
        self.assertTrue(home[0]['path'].startswith('plugin://script.najd.skinassistant/?action=apps'))
        self.assertEqual(home[0]['widget_style'], 'Landscape')
        cmds, _k, _s = b.theme_look('tv_home')
        self.assertIn('Skin.SetBool(TMDbHelper.EnableBlur)', cmds)
        # without TMDb Helper the pages keep their history rows
        self.fk.addons['plugin.video.themoviedb.helper']['enabled'] = False
        b = SectionBuilder(self.ctx)
        self.assertEqual([w['label'] for w in b.widgets('series_page')], ['سجل المسلسلات'])


# ------------------------------------------------------------------ home doctor
class DoctorTest(Base):
    def test_stale_and_empty_home_file(self):
        self.make_generated('<includes><include name="Hub_1101"/></includes>')
        old = time.time() - 600
        gen = os.path.join(self.skin_dir, '1080i', 'script-skinvariables-generator-includes-.xml')
        os.utime(gen, (old, old))
        self.assertNotIn('gen_stale', self.codes(self.scan(only=('generated',))))
        write(self.user_file('homewidgets'), J([{'label': 'x', 'path': 'videodb://recentlyaddedmovies/'}]))
        it = [i for i in self.scan(only=('generated',)) if i.code == 'gen_stale'][0]
        self.assertEqual((it.severity, it.fix, it.auto_safe), ('high', 'rebuild_home', True))
        self.make_generated('<includes></includes>')
        self.assertEqual(self.codes(self.scan(only=('generated',))), ['gen_empty'])

    def test_flow_from_symptom_to_steps_and_report(self):
        from resources.lib.repair.doctor import Doctor
        from resources.lib.ui.controller import Controller
        from resources.lib.ui.doctor import DoctorView
        d, host = FakeDialogs(), FakeHost()
        c = Controller(self.ctx, d, host, '')
        v = DoctorView(c)
        self.assertEqual(len(v.rows()), 8)                    # the question + 7 symptoms
        v.start('empty_home')
        rows = v.rows()
        self.assertIn('gen_missing', [i.code for i in DiagnosticEngineLast(self.ctx)])
        self.assertTrue(any('إصلاح كل ما وُجد' in r.label for r in rows))
        doc = Doctor(self.ctx)
        self.assertEqual(doc.next_step(), 'rebuild_home')
        d.answers = [True]
        v.run('rebuild_home')
        self.assertTrue(host.closed)                           # the skin reloads
        self.assertIn('RunScript(script.skinvariables,action=buildtemplate,force)', self.fk.builtins)
        self.assertEqual(Doctor(self.ctx).next_step(), 'clear_menu_cache')   # remembered after the reload
        path = doc.report()
        text = read(path)
        self.assertIn('الرئيسية فارغة', text)
        self.assertIn('إعادة بناء الرئيسية', text)
        self.assertTrue(os.path.basename(path).encode('ascii'))
        v.solved()
        self.assertIsNone(Doctor(self.ctx).state())

    def test_strong_steps_are_backed_up(self):
        from resources.lib.repair.engine import fix_reset_all_menus, fix_reset_skin_settings
        from resources.lib.ux.layouts import Layouts
        from resources.lib.ux.skinoptions import Looks
        write(self.user_file('hubs'), J([{'label': 'Mine', 'window': '1101'}]))
        write(self.user_file('homewidgets'), J([]))
        fix_reset_all_menus(self.ctx)
        self.assertFalse(os.path.exists(self.user_file('hubs')))
        snap = self.ctx.backups.list()[0]
        self.assertEqual(len(snap['files']), 2)
        self.assertEqual(Layouts(self.ctx).list()[0]['name'], 'قبل إرجاع كل القوائم للافتراضي')
        self.ctx.backups.restore(snap['id'])
        self.assertEqual(jload(self.user_file('hubs'))[0]['label'], 'Mine')
        fix_reset_skin_settings(self.ctx)
        self.assertIn('Skin.ResetSettings', self.fk.builtins)
        self.assertEqual(Looks(self.ctx).list()[0]['name'], 'قبل إعادة ضبط إعدادات السكن')


def DiagnosticEngineLast(ctx):
    from resources.lib.diagnostics.engine import DiagnosticEngine
    return DiagnosticEngine(ctx).last()['issues']


# ------------------------------------------------------------------ ui controller
class FakeDialogs(object):
    """Answers come from a queue; when it is empty every dialog is cancelled."""

    def __init__(self):
        self.answers = []
        self.shown = []

    def _next(self, default):
        return self.answers.pop(0) if self.answers else default

    def select(self, heading, options, preselect=-1):
        self.shown.append(('select', heading, options))
        return self._next(-1)

    def multiselect(self, heading, options):
        self.shown.append(('multiselect', heading, options))
        return self._next(None)

    def yesno(self, heading, text, yes='', no=''):
        self.shown.append(('yesno', heading, text))
        return self._next(False)

    def ok(self, heading, text):
        self.shown.append(('ok', heading, text))

    def text(self, heading, text):
        self.shown.append(('text', heading, text))

    def notify(self, text, ms=0, error=False):
        self.shown.append(('notify', text, error))

    def input(self, heading, default=''):
        return self._next(None)

    def number(self, heading, default=0):
        return self._next(None)

    def browse_folder(self, heading):
        return self._next(None)


class FakeHost(object):
    def __init__(self):
        self.closed = False
        self.refreshes = 0

    def refresh(self):
        self.refreshes += 1

    def close(self):
        self.closed = True

    def open_settings(self):
        pass

    def run_async(self, text, work, done):
        done(work(lambda n, t, name='': False))


class ControllerTest(Base):
    def controller(self):
        from resources.lib.ui.controller import Controller
        self.d, self.host = FakeDialogs(), FakeHost()
        return Controller(self.ctx, self.d, self.host, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    def test_every_section_renders_and_every_row_is_safe_to_press(self):
        from resources.lib.ui.controller import SECTIONS
        c = self.controller()
        c.run_scan(quick=False)
        for i in range(len(SECTIONS)):
            c.section = i
            rows = c.rows()
            self.assertTrue(rows, SECTIONS[i][0])
            self.assertNotIn('تعذّر عرض', rows[0].label, SECTIONS[i][0])
            for r in rows:
                if r.click and 'إعادة تحميل السكن' not in r.label:
                    c.click(r)          # every dialog is cancelled: must not crash or change files
            errors = [s for s in self.d.shown if s[0] == 'ok' and s[1] == 'حدث خطأ']
            self.assertEqual(errors, [], SECTIONS[i][0])
            while c.back():
                pass
        self.assertFalse(os.path.isdir(os.path.dirname(self.user_file('hubs'))))

    def test_widget_path_fix_from_ready_list(self):
        from resources.lib.ui.controller import WidgetsView
        from resources.lib.widgets.inspector import collect
        c = self.controller()
        c.goto('widgets')
        w = [x for x in collect(self.ctx.skin) if x.item['label'] == 'Empty path'][0]
        # ready list -> first source (recently added movies) -> confirm -> rebuild later
        self.d.answers = [0, 0, True, False]
        WidgetsView(c).edit(w, 'path')
        data = jload(self.user_file('homewidgets'))
        self.assertEqual(data[3]['path'], 'videodb://recentlyaddedmovies/')
        self.assertTrue(any(s[0] == 'ok' and 'يعمل' in s[2] for s in self.d.shown))   # retested after fix

    def test_menu_edit_flow_with_leave_guard(self):
        from resources.lib.ui.controller import MenuEditView
        c = self.controller()
        c.goto('home')
        view = MenuEditView(c, [r for r in self.ctx.skin.menus() if r.name == 'hubs'][0])
        c.push(view)
        view.ed.move((1,), -1)
        self.d.answers = [2]                 # "stay here"
        self.assertTrue(c.back())
        self.assertIs(c.view, view)
        self.d.answers = [0, True, True]     # apply -> confirm -> rebuild now
        c.back()
        self.assertEqual(jload(self.user_file('hubs'))[0]['label'], 'Shows')
        self.assertTrue(self.host.closed)
        self.assertIn('RunScript(script.skinvariables,action=buildtemplate,force)', self.fk.builtins)

    def customize(self):
        from resources.lib.ui.customize import CustomizeView
        c = self.controller()
        c.goto('customize')
        return c, CustomizeView(c)

    def test_customize_pick_najd_colour(self):
        c, v = self.customize()
        from resources.lib.ux.skinoptions import SkinOptions
        name, title, pal = SkinOptions(self.ctx).colour_settings()[0]
        self.d.answers = [len(pal)]                  # first Najd colour (gold)
        v.pick_colour(name, title, pal)
        self.assertEqual(self.fk.skin_strings['focuscolor.name'], 'ffe9b949')
        self.d.answers = [len(pal) + 10, 'e5484d']   # custom hex
        v.pick_colour(name, title, pal)
        self.assertEqual(self.fk.skin_strings['focuscolor.name'], 'ffe5484d')

    def test_customize_settings_catalogue(self):
        from resources.lib.ui.customize import SkinSettingsView
        c, v = self.customize()
        from resources.lib.ux.skinoptions import SkinOptions
        title, items = SkinOptions(self.ctx).catalog()[0]
        sv = SkinSettingsView(c, title, items)
        rows = sv.rows()
        self.assertEqual(rows[0].label2, 'غير مفعّل')
        c.click(rows[0])
        self.assertIn('Spotlight.EnableSlide', self.fk.skin_bools)
        c.click(sv.rows()[1])
        c.click(sv.rows()[1])
        self.assertEqual(self.fk.skin_strings['InfoTags.Style'], 'Text')
        self.d.answers = [True]
        c.click(sv.rows()[2])
        self.assertTrue(self.host.closed)
        self.assertEqual(self.fk.builtins[-1], 'ActivateWindow(1130)')

    def test_add_hub_section_with_widgets(self):
        c, v = self.customize()
        # name, icon (film), widget: ready list -> first source, no more widgets, confirm, rebuild later
        self.d.answers = ['أطفال', 0, 0, 0, False, True, False]
        v.add_section()
        hubs = jload(self.user_file('hubs'))
        hub = [h for h in hubs if h['window'] == '1104'][0]
        self.assertEqual((hub['label'], hub['icon'], hub.get('disabled', '')),
                         ('أطفال', 'special://skin/extras/icons/film.png', ''))
        self.assertEqual(jload(self.user_file('1104widgets'))[0]['path'], 'videodb://recentlyaddedmovies/')

    def test_bulk_widget_style(self):
        c, v = self.customize()
        self.d.answers = [2, True, False]            # "Poster", confirm, rebuild later
        v.bulk('widget_style', self.ctx.skin.widget_styles())
        self.assertTrue(all(w['widget_style'] == 'Poster' for w in jload(self.user_file('homewidgets'))))
        # 1101widgets was already all Poster: nothing to write, so its user file is not created
        self.assertFalse(os.path.exists(self.user_file('1101widgets')))

    def test_auto_fix_from_dashboard(self):
        c = self.controller()
        c.run_scan(quick=True)
        self.d.answers = [True]
        c.auto_fix()
        self.assertIn('RunScript(script.skinvariables,action=buildtemplate,force)', self.fk.builtins)


class WindowTest(Base):
    """The Kodi window class driven with fake controls: sections, remote moves, back, header skipping."""

    def test_window_navigation(self):
        import xbmcgui
        from resources.lib.ui import window as W

        class Addon(object):
            def getAddonInfo(self, k):
                return ''
        w = W.AssistantWindow('x.xml', '', ctx=self.ctx, addon=Addon())
        w.c.d = FakeDialogs()
        w.onInit()
        self.assertEqual(len(w.getControl(W.SECTION_LIST).items), 10)
        self.assertEqual(w.getProperty('Najd.Title'), 'لوحة التحكم')
        first = w.getControl(W.CONTENT_LIST).getSelectedPosition()
        self.assertNotEqual(w.rows[first].kind, 'header')
        # moving down the section list switches the section immediately
        w.getControl(W.SECTION_LIST).selectItem(4)
        w.onAction(xbmcgui.Action(W.ACTION_DOWN))
        self.assertEqual(w.getProperty('Najd.Title'), 'إدارة Widgets')
        # into the content list; header rows are skipped
        w.onClick(W.SECTION_LIST)
        self.assertEqual(w.getFocusId(), W.CONTENT_LIST)
        lst = w.getControl(W.CONTENT_LIST)
        hdr = [i for i, r in enumerate(w.rows) if r.kind == 'header'][0]
        lst.selectItem(hdr)
        w.onAction(xbmcgui.Action(W.ACTION_DOWN))
        self.assertEqual(lst.getSelectedPosition(), hdr + 1)
        # back from content goes to the section list, back again closes
        w.onAction(xbmcgui.Action(W.ACTION_BACK))
        self.assertEqual(w.getFocusId(), W.SECTION_LIST)
        w.onAction(xbmcgui.Action(W.ACTION_BACK))
        self.assertTrue(w.closing)


# ------------------------------------------------------------------ real skins (optional)
REAL = os.environ.get('NAJD_REAL_SKINS')


@unittest.skipUnless(REAL and os.path.isdir(REAL), 'set NAJD_REAL_SKINS to run against real Arctic Fuse skins')
class RealSkinTest(unittest.TestCase):
    def test_real_skins(self):
        from resources.lib.ui.controller import SECTIONS
        for sid in ('skin.arctic.fuse', 'skin.arctic.fuse.2', 'skin.arctic.fuse.3'):
            skin_dir = os.path.join(REAL, sid)
            if not os.path.isdir(skin_dir):
                continue
            profile = tempfile.mkdtemp()
            try:
                fk = FakeKodi(skin_dir, profile, sid)
                for a in ('script.skinvariables', 'script.texturemaker', 'plugin.video.themoviedb.helper',
                          'resource.images.weathericons.white', 'resource.images.studios.coloured',
                          'resource.font.robotocjksc', 'resource.images.arctic.splash'):
                    fk.addons[a] = {'version': '99.0.0'}
                ctx = make_context(fk)
                from resources.lib.diagnostics.engine import DiagnosticEngine
                t = time.time()
                issues = DiagnosticEngine(ctx).run()
                self.assertLess(time.time() - t, 10)
                serious = [i.code for i in issues if i.severity in ('critical', 'high')]
                # a fresh install has only one real problem: the home file is not generated yet
                self.assertEqual(serious, ['gen_missing'], (sid, [(i.code, i.title) for i in issues]))
                self.assertTrue(ctx.skin.widget_styles())
                from resources.lib.ui.controller import Controller
                from resources.lib.ux.sections import SectionBuilder, THEMES
                b = SectionBuilder(ctx)
                for tid in [t[0] for t in THEMES]:
                    eds = b.theme_editors(tid)
                    self.assertTrue(all(e.dirty for e in eds[:1]), (sid, tid))
                    self.assertTrue(all(b.icon(s) for s in b.theme(tid)[3]), (sid, tid))
                from resources.lib.ux.studio import ThemeStudio
                before = (set(fk.skin_bools), dict(fk.skin_strings))
                st = ThemeStudio(ctx)
                for opt in [o for o in st.options if o.mode == 'live']:
                    st.step(opt, 1)
                self.assertTrue(st.session, sid)
                st.cancel()
                self.assertEqual((set(fk.skin_bools), dict(fk.skin_strings)), before, sid)
                c = Controller(ctx, FakeDialogs(), FakeHost(), '')
                for i in range(len(SECTIONS)):
                    c.section = i
                    rows = c.rows()
                    self.assertNotIn('تعذّر عرض', rows[0].label, (sid, SECTIONS[i][0]))
            finally:
                shutil.rmtree(profile, ignore_errors=True)


if __name__ == '__main__':
    unittest.main()
