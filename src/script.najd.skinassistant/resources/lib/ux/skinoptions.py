# -*- coding: utf-8 -*-
"""Everything the installed skin lets the user change, discovered from the skin's own files.

Nothing here is a hard-coded list of Arctic Fuse options: colour settings, colour schemes, backgrounds,
the full settings catalogue, Kodi colour/font/texture themes are all read from the skin folder, so the
same code adapts to AF1/AF2/AF3 versions and to other skins.

Every change goes through `LookChanger`, which records the previous value of each skin setting so the
whole thing can be undone, and which never runs a command containing unresolved skin variables."""
import json
import os
import re
import time
import xml.etree.ElementTree as ET

from resources.lib.core import safeio
from resources.lib.ux.presets import SkinSettings
from resources.lib.ux.skinstrings import SkinStrings

HEX = re.compile(r'^[0-9a-fA-F]{8}$')
_SKIN_CMD = re.compile(r'^\s*Skin\.(ToggleSetting|SetBool|Reset|SetString|SetNumeric)\s*\((.*)\)\s*$', re.I)
OPENS_WINDOW = re.compile(r'^\s*(ActivateWindow|Dialog\.Open|Addon\.OpenSettings|RunScript|RunAddon|InstallAddon)', re.I)

KODI_LOOK = (('lookandfeel.skincolors', 'ألوان السكن (ثيم الألوان)'),
             ('lookandfeel.font', 'خطوط السكن'),
             ('lookandfeel.skintheme', 'ثيم الصور والأشكال'))

COLOUR_TITLES = {
    'focuscolor.name': 'لون التمييز (العنصر المحدد)',
    'gradientcolor.name': 'لون التدرج',
    'watchedprogresscolor.name': 'لون شريط المشاهدة',
}
NAJD_PALETTE = (('ذهبي نجد', 'ffe9b949'), ('أخضر', 'ff5ccb8a'), ('أزرق سماوي', 'ff5a9be0'), ('برتقالي', 'fff08a3c'),
                ('أحمر', 'ffe5484d'), ('بنفسجي', 'ff8e6cef'), ('وردي', 'ffe91e63'), ('فيروزي', 'ff00bfa5'),
                ('أبيض', 'ffffffff'), ('رمادي فاتح', 'ffb0bec5'))
BG_NAMES = {'green': 'أخضر', 'coal': 'فحمي', 'purple': 'بنفسجي', 'pink': 'وردي', 'blue': 'أزرق', 'orange': 'برتقالي',
            'slate': 'أردوازي', 'classic': 'كلاسيكي', 'onyx': 'أسود'}
VOLATILE = ('script-', 'skinvariables', 'hash', 'rebuilddatetime', 'lastscene', 'kodiprofile', 'firstrun', 'version')


def split_args(s):
    parts = [p.strip() for p in s.split(',', 1)]
    return parts[0], (parts[1] if len(parts) > 1 else None)


class SettingItem(object):
    def __init__(self, key, category, label, desc, actions, toggle=None, selected=None, label2=''):
        self.key = key
        self.category = category
        self.label = label
        self.desc = desc
        self.actions = actions            # [(condition_or_None, builtin)] evaluated when pressed
        self.toggle = toggle              # Skin.ToggleSetting name when this is an on/off option
        self.selected = selected          # condition that tells whether it is on
        self.label2 = label2

    @property
    def opens_window(self):
        return any(OPENS_WINDOW.match(a) for _c, a in self.actions)

    @property
    def string_setting(self):
        """The skin string this item cycles through, when every action sets the same one."""
        names = set()
        for _c, a in self.actions:
            m = _SKIN_CMD.match(a)
            if not m or m.group(1).lower() not in ('setstring', 'reset'):
                return None
            names.add(split_args(m.group(2))[0])
        return names.pop() if len(names) == 1 else None


class SkinOptions(object):
    def __init__(self, ctx):
        self.ctx = ctx
        self.kodi = ctx.kodi
        self.skin = ctx.skin
        self.strings = SkinStrings(self.kodi, self.skin.path)
        self._index = None

    @property
    def index(self):
        if self._index is None:
            self._index = self.skin.xml_text_index()
        return self._index

    def text(self, s):
        return self.strings.resolve(s)

    # ------------------------------------------------------------ settings catalogue
    def catalog(self):
        """[(category_title, [SettingItem])] from the skin's own settings definition."""
        path = os.path.join(self.skin.path, 'shortcuts', 'skinvariables-skinsettings.json')
        data, _err = safeio.read_json(path)
        if isinstance(data, dict) and isinstance(data.get('settings'), dict):
            return self._catalog_json(data)
        return self._catalog_xml()

    def _catalog_json(self, data):
        cats = data.get('categories') or {}
        groups = data.get('groups') or {}
        out = {}
        order = list(cats)
        for key, s in data['settings'].items():
            vis = s.get('visible')
            if vis and '$' not in vis and not self.kodi.cond(vis):
                continue
            actions = []
            for o in s.get('onclick') or []:
                a = o.get('action') if isinstance(o, dict) else o
                c = o.get('condition') if isinstance(o, dict) else None
                if a:
                    actions.append((c or None, a))
            if not actions or any('$' in (c or '') for c, _a in actions):
                continue          # conditions only the skin itself can evaluate
            toggle = self._toggle(actions)
            sel = s.get('selected')
            group = groups.get(s.get('group'), {})
            cat = group.get('category') or 'other'
            title = self.text(cats.get(cat, {}).get('label', cat)) or cat
            gtitle = self.text(group.get('label', ''))
            label = self.text(s.get('label', '')) or key.replace('_', ' ')
            item = SettingItem(key, title, label, (gtitle + ' — ' if gtitle else '') + self.text(s.get('description', '')),
                               actions, toggle, sel if s.get('control') == 'radiobutton' else None)
            out.setdefault((order.index(cat) if cat in order else 99, title), []).append(item)
        return [(t, items) for (_o, t), items in sorted(out.items())]

    def _catalog_xml(self):
        """Fallback for skins without a JSON catalogue: any element in the skin-settings XML that has a
        label and onclick children. Categories come from the enclosing <include name=...>."""
        files = [f for f in self.skin.xml_files() if 'skinsettings' in os.path.basename(f).lower()]
        out, seen = {}, set()
        for f in files:
            try:
                root = ET.parse(f).getroot()
            except ET.ParseError:
                continue
            self._walk_xml(root, 'عام', out, seen)
        return [(t, items) for t, items in out.items() if items]

    def _walk_xml(self, el, cat, out, seen):
        name = el.get('name') if el.tag == 'include' else None
        if name:
            nice = re.sub(r'^(SkinSettings_)?(Items_)?', '', name).replace('_', ' ').strip()
            cat = nice or cat
        label = el.find('label')
        clicks = [(c.get('condition'), c.text.strip()) for c in el.findall('onclick') if c.text and c.text.strip()]
        usable = clicks and not any('$' in (c or '') + a for c, a in clicks)
        if label is not None and usable and label.text:
            text = self.text(label.text)
            toggle = self._toggle(clicks)
            sel = el.findtext('selected')
            sel = sel if sel and '$' not in sel else None
            key = (text, tuple(clicks))
            if text and key not in seen:
                seen.add(key)
                out.setdefault(cat, []).append(
                    SettingItem('%s:%d' % (cat, len(seen)), cat, text, '', clicks, toggle,
                                sel or ('Skin.HasSetting(%s)' % toggle if toggle else None)))
        for ch in el:
            self._walk_xml(ch, cat, out, seen)

    @staticmethod
    def _toggle(actions):
        if len(actions) == 1 and not actions[0][0]:
            m = _SKIN_CMD.match(actions[0][1])
            if m and m.group(1).lower() == 'togglesetting':
                return m.group(2).strip()
        return None

    def commands_for(self, item):
        """The builtins a press runs now: every condition is evaluated first, against the current state,
        the way Kodi does it for a button with several conditional onclick actions."""
        return [a for c, a in item.actions if not c or self.kodi.cond(c)]

    def is_on(self, item):
        cond = item.selected or ('Skin.HasSetting(%s)' % item.toggle if item.toggle else None)
        if not cond or '$' in cond:
            return None
        return self.kodi.cond(cond)

    # ------------------------------------------------------------ colours
    def colour_settings(self):
        """[(setting_name, title, [(label, hex)])] for colour strings the skin really sets."""
        found = {}
        for name, value in re.findall(r'Skin\.SetString\(\s*([\w.]*colou?r[\w.]*)\s*,\s*([0-9a-fA-F]{8})\s*\)',
                                      self.index, re.I):
            found.setdefault(name, [])
            if value.lower() not in found[name]:
                found[name].append(value.lower())
        names = dict(re.findall(r'<param name="label">([^<]*)</param>\s*<param name="colou?r">([0-9a-fA-F]{8})</param>',
                                self.index))
        labels = dict((v.lower(), self.text(k)) for k, v in names.items())
        out = []
        for name in sorted(found, key=lambda n: (n not in COLOUR_TITLES, n)):
            pal = [(labels.get(h) or ('#' + h[2:].upper()), h) for h in found[name]]
            out.append((name, COLOUR_TITLES.get(name, name.replace('.name', '')), pal))
        return out

    def current_string(self, name):
        return self.kodi.info('Skin.String(%s)' % name)

    # ------------------------------------------------------------ colour schemes
    def schemes(self):
        """[(label, accent_hex, [builtins])] — the skin's ready colour schemes."""
        meta = {}
        for block in re.findall(r'<include content="[^"]*Colour_Preset">(.*?)</include>', self.index, re.S):
            p = dict(re.findall(r'<param name="(\w+)">([^<]*)</param>', block))
            if p.get('scheme'):
                meta[p['scheme']] = (self.text(p.get('label', '')) or p['scheme'], p.get('accent', ''))
        out = []
        for scheme, body in re.findall(r'<include name="Action_Scheme_Onclick_(\w+)">(.*?)</include>', self.index, re.S):
            actions = []
            for cond, act in re.findall(r'<onclick(?:\s+condition="([^"]*)")?>([^<]*)</onclick>', body):
                act = act.strip()
                if '$' in act:
                    continue                 # needs the skin to resolve variables
                if cond and not (cond.startswith('!') and '$EXP' in cond) and ('$' in cond or not self.kodi.cond(cond)):
                    continue                 # keep the default (non-optional-feature) branch only
                actions.append(act)
            if actions:
                label, accent = meta.get(scheme, (scheme, ''))
                out.append((label, accent, actions))
        return out

    # ------------------------------------------------------------ backgrounds
    def backgrounds(self):
        """[(label, special_path)] background images shipped with the skin, when it uses Background.Image."""
        if 'Skin.String(Background.Image)'.lower() not in self.index.lower():
            return []
        root = os.path.join(self.skin.path, 'extras', 'backgrounds')
        out = []
        for base, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if d.lower() not in ('icons', 'holiday', 'masks')]
            for f in sorted(files):
                if f.lower().endswith('.jpg'):
                    rel = os.path.relpath(os.path.join(base, f), self.skin.path).replace(os.sep, '/')
                    name = os.path.splitext(f)[0].replace('_', ' ')
                    key = name.replace(' blur', '').strip().lower()
                    if key in BG_NAMES:
                        name = BG_NAMES[key] + (' (ضبابي)' if name.endswith(' blur') else '')
                    out.append((name, 'special://skin/' + rel))
        return sorted(out)

    # ------------------------------------------------------------ dialog backgrounds and accent helpers
    DIALOG_IMAGE = 'Background.DialogImage'
    DIALOG_NAMES = {'Adaptive': 'تلقائي (حسب الصورة)', 'Blue': 'أزرق', 'Blush': 'وردي فاتح', 'Chalk': 'طباشيري فاتح',
                    'Coal': 'فحمي', 'Green': 'أخضر', 'Onyx': 'أسود', 'Pink': 'وردي', 'Purple': 'بنفسجي', 'Slate': 'أردوازي'}

    def string_values(self, name):
        """Literal values the skin itself assigns to a skin string (no variables)."""
        vals = []
        for v in re.findall(r'Skin\.SetString\(\s*%s\s*,\s*([^)$]+?)\s*\)' % re.escape(name), self.index):
            if v not in vals:
                vals.append(v)
        return vals

    def dialog_backgrounds(self):
        """[(label, value)] for the window/dialog background, '' = skin default."""
        vals = self.string_values(self.DIALOG_IMAGE)
        if not vals:
            return []
        return [('الافتراضي', '')] + [(self.DIALOG_NAMES.get(v, v), v) for v in vals]

    def has_bool(self, name):
        return self.skin.has_skin_setting(name)

    def accent_commands(self, value):
        """Set the highlight colour like the skin's own wizard does: a coloured highlight uses dark
        selected text (RevertSelectedText), the default white highlight does not."""
        name = 'focuscolor.name'
        if not value:
            cmds = ['Skin.Reset(%s)' % name]
            if self.has_bool('RevertSelectedText'):
                cmds.append('Skin.Reset(RevertSelectedText)')
            return cmds
        if value.lower() == 'ffffffff':
            # white must be set explicitly: the skin's default highlight is not white everywhere (AF1/AF2: pink).
            # A white highlight needs dark text: AF1/AF2 call it InvertSelectedText, AF3 shows it by default.
            cmds = ['Skin.SetString(%s,ffffffff)' % name]
            if self.has_bool('RevertSelectedText'):
                cmds.append('Skin.Reset(RevertSelectedText)')
            if self.has_bool('InvertSelectedText'):
                cmds.append('Skin.SetBool(InvertSelectedText)')
            return cmds
        cmds = ['Skin.SetString(%s,%s)' % (name, value.lower())]
        if self.has_bool('RevertSelectedText'):
            cmds.append('Skin.SetBool(RevertSelectedText)')
        if self.has_bool('InvertSelectedText'):
            cmds.append('Skin.Reset(InvertSelectedText)')
        return cmds

    def background_for(self, keyword):
        """Path of the skin background that best matches a colour keyword (blur set first)."""
        if not keyword:
            return None
        bgs = self.backgrounds()
        for _l, p in bgs:
            if p.endswith('/blur/%s_blur.jpg' % keyword):
                return p
        for _l, p in bgs:
            if keyword in p.rsplit('/', 1)[-1].lower():
                return p
        return None

    def background_commands(self, path):
        """Set the skin background like the skin's own wizard: it also asks TMDb Helper to prepare the blurred
        copy (the skin passes a variable there; here the real path is known)."""
        if not path:
            return ['Skin.Reset(Background.Image)']
        cmds = ['Skin.SetString(Background.Image,%s)' % path]
        if 'blur_image=' in self.index and (self.kodi.addon('plugin.video.themoviedb.helper') or {}).get('enabled'):
            cmds.append('RunScript(plugin.video.themoviedb.helper,blur_image=%s,prefix=SimpleBackground)' % path)
        return cmds

    COLOUR_TEMPLATES = 'skinvariables-build-colortemplates.json'

    def texture_commands(self):
        """AF1/AF2 draw the focus highlight from textures script.texturemaker generates from the colours; the
        skin rebuilds them with its own routine after a colour change. Empty for skins without it (AF3)."""
        if not os.path.isfile(os.path.join(self.skin.path, 'shortcuts', self.COLOUR_TEMPLATES)):
            return []
        if not (self.kodi.addon('script.texturemaker') or {}).get('enabled'):
            return []
        return ['RunScript(script.skinvariables,run_executebuiltin=special://skin/shortcuts/%s,use_rules)'
                % self.COLOUR_TEMPLATES]

    def scheme_for_accent(self, accent):
        for label, acc, actions in self.schemes():
            if acc and accent and acc.lower() == accent.lower():
                return label, actions
        return None

    # ------------------------------------------------------------ kodi-level looks
    def kodi_looks(self):
        """[(setting_id, title, [(label, value)])] colour themes, fontsets and texture themes of this skin."""
        out = []
        colours = [('الافتراضي', 'SKINDEFAULT')]
        try:
            colours += [(f[:-4], f[:-4]) for f in sorted(os.listdir(os.path.join(self.skin.path, 'colors')))
                        if f.endswith('.xml') and f != 'defaults.xml']
        except OSError:
            pass
        fonts = []
        for folder in self.skin.res_folders():
            try:
                root = ET.parse(os.path.join(self.skin.path, folder, 'Font.xml')).getroot()
                fonts += [(fs.get('id'), fs.get('id')) for fs in root.findall('fontset') if fs.get('id')]
            except (ET.ParseError, IOError, OSError):
                continue
        themes = [('الافتراضي', 'SKINDEFAULT')]
        try:
            themes += [(f[:-4], f[:-4]) for f in sorted(os.listdir(os.path.join(self.skin.path, 'media')))
                       if f.endswith('.xbt') and f.lower() != 'textures.xbt']
        except OSError:
            pass
        for (sid, title), opts in zip(KODI_LOOK, (colours, fonts, themes)):
            if len(opts) > 1:
                out.append((sid, title, opts))
        return out

    # ------------------------------------------------------------ icons
    def icons(self):
        folder = os.path.join(self.skin.path, 'extras', 'icons')
        try:
            names = sorted(f for f in os.listdir(folder) if f.lower().endswith('.png'))
        except OSError:
            return []
        return [(os.path.splitext(f)[0], 'special://skin/extras/icons/' + f) for f in names]

    # ------------------------------------------------------------ whole looks
    def setting_names(self):
        text = self.index
        try:
            text += safeio.read_text(os.path.join(self.skin.path, 'shortcuts', 'skinvariables-skinsettings.json'))
        except (IOError, OSError):
            pass
        bools = set(re.findall(r'Skin\.(?:HasSetting|ToggleSetting|SetBool)\(([\w.\-]+)\)', text))
        strings = set(re.findall(r'Skin\.(?:String|SetString)\(([\w.\-]+)[,)]', text))

        def keep(n):
            low = n.lower()
            return not any(v in low for v in VOLATILE)
        return sorted(n for n in bools if keep(n)), sorted(n for n in strings if keep(n))

    def capture(self):
        bools, strings = self.setting_names()
        look = {'bools': [b for b in bools if self.kodi.cond('Skin.HasSetting(%s)' % b)],
                'known_bools': bools,
                'strings': dict((s, self.kodi.info('Skin.String(%s)' % s)) for s in strings),
                'kodi': {}}
        for sid, _t in KODI_LOOK + (('lookandfeel.skinzoom', ''),):
            v = self.kodi.get_setting(sid)
            if v is not None:
                look['kodi'][sid] = v
        return look

    def look_commands(self, look):
        on = set(look.get('bools', []))
        cmds = ['Skin.SetBool(%s)' % b if b in on else 'Skin.Reset(%s)' % b for b in look.get('known_bools', [])]
        for name, value in look.get('strings', {}).items():
            cmds.append('Skin.SetString(%s,%s)' % (name, value) if value else 'Skin.Reset(%s)' % name)
        return cmds


def snapshot_setting(kodi, skin, cmd):
    """(name, previous_state) for a Skin.* command, reading only the setting type it touches: asking Kodi
    for the other type registers an empty setting of that type in the skin's settings file."""
    m = _SKIN_CMD.match(cmd)
    if not m:
        return None, None
    verb = m.group(1).lower()
    name = split_args(m.group(2))[0]
    if verb in ('setstring', 'setnumeric'):
        is_string = True
    elif verb in ('setbool', 'togglesetting'):
        is_string = False
    else:                                   # Reset: decide from how the skin itself reads the setting
        is_string = ('Skin.String(%s' % name).lower() in skin.xml_text_index().lower()
    if is_string:
        return name, {'string': kodi.info('Skin.String(%s)' % name), 'bool': False, 'type': 'string'}
    return name, {'bool': kodi.cond('Skin.HasSetting(%s)' % name), 'string': '', 'type': 'bool'}


def restore_setting(kodi, name, was):
    if was.get('type') == 'string' or was.get('string'):
        kodi.builtin('Skin.SetString(%s,%s)' % (name, was['string']) if was.get('string') else 'Skin.Reset(%s)' % name)
    else:
        kodi.builtin('Skin.SetBool(%s)' % name if was.get('bool') else 'Skin.Reset(%s)' % name)


class LookChanger(object):
    """Runs skin builtins while remembering what each touched setting was, for a full undo."""

    def __init__(self, ctx):
        self.ctx = ctx
        self.kodi = ctx.kodi
        self.ss = SkinSettings(ctx)

    def _remember(self, undo, cmd):
        bucket = undo.setdefault('looks', {}).setdefault(self.ctx.skin.id, {})
        name, state = snapshot_setting(self.kodi, self.ctx.skin, cmd)
        if name and name not in bucket:
            bucket[name] = state

    def run(self, commands, reason):
        """Execute commands; returns (done, skipped). Commands with unresolved variables are skipped."""
        undo = self.ss._undo()
        done, skipped = [], []
        for cmd in commands:
            if '$' in cmd:
                skipped.append(cmd)
                continue
            self._remember(undo, cmd)
            self.kodi.builtin(cmd)
            done.append(cmd)
        self.ss._save_undo(undo)
        if done:
            self.ctx.changes.add('look', '%s (%d أمر)' % (reason, len(done)))
        return done, skipped

    def set_kodi(self, values, reason):
        return self.ss.apply_kodi(values, reason)


def undo_looks(ctx):
    """Restore every skin setting changed through LookChanger. Returns how many were restored."""
    ss = SkinSettings(ctx)
    undo = ss._undo()
    bucket = undo.get('looks', {}).pop(ctx.skin.id, {})
    for name, was in bucket.items():
        restore_setting(ctx.kodi, name, was)
    ss._save_undo(undo)
    if bucket:
        ctx.changes.add('look_undo', 'استعادة %d إعداد مظهر' % len(bucket))
    return len(bucket)


class Looks(object):
    """Named snapshots of the whole skin appearance (all skin settings + Kodi look settings)."""

    def __init__(self, ctx):
        self.ctx = ctx
        self.root = ctx.path('looks', ctx.skin.id)

    def list(self):
        if not os.path.isdir(self.root):
            return []
        out = []
        for f in sorted(os.listdir(self.root)):
            data, _ = safeio.read_json(os.path.join(self.root, f))
            if isinstance(data, dict):
                data['file'] = os.path.join(self.root, f)
                out.append(data)
        return sorted(out, key=lambda d: d.get('time', 0), reverse=True)

    def save(self, name):
        look = SkinOptions(self.ctx).capture()
        look.update({'name': name, 'time': time.time(), 'skin': self.ctx.skin.id, 'skin_version': self.ctx.skin.version})
        from resources.lib.ux.layouts import ascii_name
        for old in self.list():                      # saving under an existing name replaces it
            if old.get('name') == name:
                self.delete(old)
        used = [f[:-5] for f in os.listdir(self.root)] if os.path.isdir(self.root) else []
        fname = ascii_name(name, 'look', used)
        safeio.atomic_write(os.path.join(self.root, fname + '.json'), json.dumps(look, ensure_ascii=False, indent=1),
                            safeio.validate_json_text)
        self.ctx.changes.add('look_save', 'حفظ المظهر «%s»' % name)
        return look

    def apply(self, look):
        opts = SkinOptions(self.ctx)
        done, _skipped = LookChanger(self.ctx).run(opts.look_commands(look), 'تطبيق المظهر «%s»' % look.get('name'))
        kodi_vals = dict((k, v) for k, v in (look.get('kodi') or {}).items())
        changed = LookChanger(self.ctx).set_kodi(kodi_vals, 'تطبيق المظهر «%s»' % look.get('name'))
        return len(done) + len(changed)

    def delete(self, look):
        f = look.get('file')
        if f and os.path.dirname(f) == self.root and os.path.isfile(f):
            os.remove(f)
