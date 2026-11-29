# -*- coding: utf-8 -*-
"""What the add-on needs to know about a skin.

`SkinAdapter` covers any skin (XML checks, dependencies, settings lookup).
`SkinVariablesSkin` adds menus/widgets for skins built on script.skinvariables.
Concrete skins (Arctic Fuse 1/2/3) only add names, titles and presets, so a new skin
is a small subclass registered in skins.registry."""
import io
import json
import os
import re
import xml.etree.ElementTree as ET

from resources.lib.core import safeio


def _vtuple(v):
    return tuple(int(x) for x in re.findall(r'\d+', (v or '').split('~')[0])[:4])


def version_lower(have, need):
    return _vtuple(have) < _vtuple(need)


class MenuRef(object):
    """One menu file: where the skin's default lives and where the user's copy lives."""

    def __init__(self, name, title, default_path, user_path, kind='menu', main=False, hub=None):
        self.name = name
        self.title = title
        self.default_path = default_path
        self.user_path = user_path
        self.kind = kind            # 'menu' or 'widgets' (a file whose items are all widgets)
        self.main = main            # the menu that builds the home screen
        self.hub = hub              # AF3: the hub item this file belongs to

    @property
    def filename(self):
        return os.path.basename(self.user_path)

    def __repr__(self):
        return '<MenuRef %s>' % self.name


class SkinAdapter(object):
    family = 'generic'
    family_title = 'سكن غير مدعوم بالكامل'
    supports_menus = False

    def __init__(self, kodi, skin_id):
        self.kodi = kodi
        self.id = skin_id
        self.path = kodi.translate('special://skin/')
        self.profile = kodi.translate('special://profile/')
        self._xml_index = None
        self._manifest = None

    # ---------- identity ----------
    @property
    def manifest(self):
        if self._manifest is None:
            try:
                self._manifest = ET.parse(os.path.join(self.path, 'addon.xml')).getroot()
            except (ET.ParseError, IOError, OSError):
                self._manifest = ET.Element('addon')
        return self._manifest

    @property
    def name(self):
        return self.manifest.get('name') or self.id

    @property
    def version(self):
        return self.manifest.get('version') or ''

    def res_folders(self):
        out = []
        for ext in self.manifest.findall('extension'):
            for res in ext.findall('res'):
                f = res.get('folder')
                if f and f not in out:
                    out.append(f)
        return out or ['1080i']

    def requirements(self):
        """[(addon_id, min_version, optional)] from the skin's addon.xml."""
        out = []
        req = self.manifest.find('requires')
        for imp in (req.findall('import') if req is not None else []):
            aid = imp.get('addon')
            if aid and not aid.startswith('xbmc.') and not aid.startswith('kodi.'):
                out.append((aid, imp.get('version') or '', imp.get('optional') == 'true'))
        return out

    def critical_addons(self):
        return set()

    # ---------- files ----------
    def xml_files(self):
        out = []
        for folder in self.res_folders():
            d = os.path.join(self.path, folder)
            if os.path.isdir(d):
                out.extend(os.path.join(d, f) for f in sorted(os.listdir(d)) if f.lower().endswith('.xml'))
        return out

    def settings_file(self):
        return os.path.join(self.profile, 'addon_data', self.id, 'settings.xml')

    def xml_text_index(self):
        """All skin XML as one string (read once), used to confirm a setting really exists."""
        if self._xml_index is None:
            parts = []
            for f in self.xml_files():
                try:
                    with io.open(f, 'r', encoding='utf-8', errors='ignore') as fh:
                        parts.append(fh.read())
                except (IOError, OSError):
                    pass
            self._xml_index = '\n'.join(parts)
        return self._xml_index

    def has_skin_setting(self, name):
        return ('Skin.HasSetting(%s)' % name).lower() in self.xml_text_index().lower()

    def generated_files(self):
        """[(filename_in_res_folder, rebuildable)] files the skin expects to be generated at run time."""
        return []

    # ---------- menus (none for a generic skin) ----------
    def menus(self):
        return []

    def presets(self):
        return []

    def widget_styles(self):
        return []

    def supports_widget_limit(self):
        return False

    def supports_disabled(self):
        return False

    def light_settings(self):
        """[(skin_setting, wanted_bool, title)] that make the skin lighter, filtered to what exists."""
        return []

    def can_rebuild(self):
        return False

    def rebuild_home(self):
        return False

    def after_menu_write(self, ref):
        pass

    def reload_widgets(self):
        import time
        self.kodi.set_home_prop('TMDbHelper.Widgets.Reload', str(time.time()))


class SkinVariablesSkin(SkinAdapter):
    """A skin whose menus are script.skinvariables JSON nodes."""
    family = 'skinvariables'
    family_title = 'سكن يعتمد على Skin Variables'
    supports_menus = True
    PREFIX = 'skinvariables-shortcut-'
    NOT_MENUS = ('config', 'context')
    SKIP_PREFIXES = ('ratings',)
    MENU_TITLES = {}
    MAIN_MENU = None
    PRESET_DIRS = ('presets', 'prebuilt')
    CACHE_PROP = 'SkinVariables.ShortcutsNode.%s'
    RELOAD_PROP = 'SkinVariables.ShortcutsNode.Reload'
    LIGHT = (
        ('Background.DisableVideo', True, 'إيقاف الفيديو في الخلفية'),
        ('TMDbHelper.EnableBlur', False, 'إيقاف تمويه الخلفية (Blur)'),
        ('Trailers.EnableAutoPlayback', False, 'إيقاف التشغيل التلقائي للإعلانات'),
        ('Trailers.DisableAutoPlayback.Spotlight', True, 'إيقاف إعلانات Spotlight'),
        ('Spotlight.EnableSlide', False, 'إيقاف تقليب Spotlight التلقائي'),
        ('Textboxes.DisableAutoscroll', True, 'إيقاف تمرير النصوص التلقائي'),
        ('Labels.Autoscroll', False, 'إيقاف تمرير العناوين التلقائي'),
        ('Background.ExtraFanart', False, 'إيقاف عرض صور الخلفية المتعددة'),
    )

    def critical_addons(self):
        return {'script.skinvariables'}

    # ---------- where things are ----------
    @property
    def shortcuts_dir(self):
        return os.path.join(self.path, 'shortcuts')

    @property
    def skin_user(self):
        return self.kodi.info('Skin.String(SkinVariables.SkinUser)') or ''

    @property
    def node_folder_name(self):
        return '%s-%s' % (self.id, self.skin_user) if self.skin_user else self.id

    @property
    def nodes_dir(self):
        return os.path.join(self.profile, 'addon_data', 'script.skinvariables', 'nodes', self.node_folder_name)

    def _menu_name(self, filename):
        m = re.match(r'^%s(.+)\.json$' % re.escape(self.PREFIX), filename)
        return m.group(1) if m else None

    def _list_names(self, folder):
        try:
            return [n for n in (self._menu_name(f) for f in os.listdir(folder)) if n]
        except OSError:
            return []

    def menu_title(self, name):
        return self.MENU_TITLES.get(name, name)

    def is_menu_name(self, name):
        return name not in self.NOT_MENUS and not name.startswith(self.SKIP_PREFIXES)

    def menu_ref(self, name, **kw):
        fname = '%s%s.json' % (self.PREFIX, name)
        kind = 'widgets' if name.endswith('widgets') else 'menu'
        return MenuRef(name, kw.pop('title', None) or self.menu_title(name),
                       os.path.join(self.shortcuts_dir, fname), os.path.join(self.nodes_dir, fname),
                       kind=kind, main=(name == self.MAIN_MENU), **kw)

    def menus(self):
        names = []
        for n in self._list_names(self.shortcuts_dir) + self._list_names(self.nodes_dir):
            if n not in names and self.is_menu_name(n):
                names.append(n)
        refs = [self.menu_ref(n) for n in names]
        # only list-type files are menus
        out = []
        for r in refs:
            data = None
            for p in (r.user_path, r.default_path):
                data, err = safeio.read_json(p)
                if data is not None or err != 'missing':
                    break
            if data is None or isinstance(data, list):
                out.append(r)
        out.sort(key=lambda r: (not r.main, r.kind != 'menu', r.name))
        return out

    # ---------- what the generator supports ----------
    def _generator_text(self):
        parts = []
        gen = os.path.join(self.shortcuts_dir, 'generator')
        for base, _dirs, files in os.walk(gen):
            for f in files:
                try:
                    with io.open(os.path.join(base, f), 'r', encoding='utf-8', errors='ignore') as fh:
                        parts.append(fh.read())
                except (IOError, OSError):
                    pass
        return '\n'.join(parts)

    def widget_styles(self):
        found = re.findall(r'\{item_widget_style\}==([A-Za-z]+)', self._generator_text())
        return sorted(set(found))

    def supports_widget_limit(self):
        return '{item_widget_limit}' in self._generator_text()

    def supports_disabled(self):
        return '{item_disabled}' in self._generator_text()

    def generated_files(self):
        out = []
        try:
            names = os.listdir(self.shortcuts_dir)
        except OSError:
            return out
        for f in names:
            if not (f.startswith('skinvariables-generator') and f.endswith('.json')):
                continue
            data, _err = safeio.read_json(os.path.join(self.shortcuts_dir, f))
            if isinstance(data, dict) and data.get('output'):
                out.append((data['output'].replace('{skinuser}', self.skin_user), data.get('folder') or '1080i', f))
        return out

    def presets(self):
        """[(title, folder)] ready-made menu sets that ship with the skin."""
        out = []
        for d in self.PRESET_DIRS:
            root = os.path.join(self.shortcuts_dir, d)
            if not os.path.isdir(root):
                continue
            for name in sorted(os.listdir(root)):
                folder = os.path.join(root, name)
                if os.path.isdir(folder) and any(f.endswith('.json') for f in os.listdir(folder)):
                    out.append((name, folder))
        return out

    def light_settings(self):
        return [(k, v, t) for k, v, t in self.LIGHT if self.has_skin_setting(k)]

    # ---------- after writing ----------
    def after_menu_write(self, ref):
        """Drop skinvariables' cached copy so its editor cannot write the old menu back."""
        import time
        self.kodi.clear_home_prop(self.CACHE_PROP % ('%s-%s' % (self.node_folder_name, ref.filename)))
        self.kodi.set_home_prop(self.RELOAD_PROP, str(time.time()))

    def can_rebuild(self):
        a = self.kodi.addon('script.skinvariables')
        return bool(a and a.get('enabled'))

    def rebuild_home(self):
        """Regenerate the home-screen includes. skinvariables reloads the skin when it is done."""
        if not self.can_rebuild():
            return False
        # skins (and tools such as AB Tools) also read the rebuild date: keep it current
        if 'shortcuts.rebuilddatetime' in self.xml_text_index().lower() or self.has_rebuild_stamp():
            import time
            self.kodi.builtin('Skin.SetString(Shortcuts.RebuildDateTime,%s)' % time.strftime('%Y%m%d%H%M%S'))
        self.kodi.builtin('RunScript(script.skinvariables,action=buildtemplate,force)')
        return True

    def has_rebuild_stamp(self):
        try:
            return 'RebuildDateTime' in safeio.read_text(os.path.join(self.shortcuts_dir, 'skinvariables-build-templates.json'))
        except (IOError, OSError):
            return False

    def clear_menu_cache(self):
        """Drop skinvariables' cached copy of every menu (window properties), so the next build and the
        skin's own editor read the files on disk."""
        for ref in self.menus():
            self.kodi.clear_home_prop(self.CACHE_PROP % ('%s-%s' % (self.node_folder_name, ref.filename)))
        import time
        self.kodi.set_home_prop(self.RELOAD_PROP, str(time.time()))

    def reload_widgets(self):
        import time
        now = str(time.time())
        self.kodi.set_home_prop('TMDbHelper.Widgets.Reload', now)
        self.kodi.set_home_prop(self.RELOAD_PROP, now)


def load_json_list(path):
    data, err = safeio.read_json(path)
    if err:
        return None, err
    if not isinstance(data, list):
        return None, 'not a list'
    return data, None


def dumps(data):
    return json.dumps(data, ensure_ascii=False, indent=4)
