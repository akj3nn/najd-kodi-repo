# -*- coding: utf-8 -*-
"""«صمم ثيمك» — the live theme designer.

The designer is a panel on the left side of the screen, opened over the real Kodi home screen. Options the
skin reads live (accent colour, colour schemes, Home background, window background, blur and motion options)
are applied immediately, so the home screen on the right shows the result while choosing. Options that need
the skin to rebuild or reload (widget style, interface size, Kodi colour/font themes) are collected and applied
on «تطبيق». «إلغاء» puts every live change back exactly as it was when the designer opened."""
from resources.lib.ux.skinoptions import NAJD_PALETTE, LookChanger, SkinOptions, split_args, _SKIN_CMD

LIVE, LATER = 'live', 'later'


class StudioOption(object):
    def __init__(self, key, title, desc, values, index=0, mode=LIVE):
        self.key = key
        self.title = title
        self.desc = desc
        self.values = values            # [(label, payload, swatch_argb, thumb_path)]
        self.index = index
        self.mode = mode

    @property
    def label(self):
        return self.values[self.index][0] if self.values else ''

    @property
    def payload(self):
        return self.values[self.index][1] if self.values else None

    @property
    def swatch(self):
        return self.values[self.index][2] if self.values else ''

    @property
    def thumb(self):
        return self.values[self.index][3] if self.values else ''


def _v(label, payload=None, swatch='', thumb=''):
    return (label, payload, swatch, thumb)


def _swatch(h):
    return ('FF' + h[2:]).upper() if h else 'FFFFFFFF'


class ThemeStudio(object):
    def __init__(self, ctx):
        self.ctx = ctx
        self.kodi = ctx.kodi
        self.o = SkinOptions(ctx)
        self.session = {}               # setting name -> {'bool', 'string'} as it was when the designer opened
        self.changes = 0
        self.options = self._build()

    # ------------------------------------------------------------ options from what the skin offers
    def _build(self):
        o, out = self.o, []
        schemes = o.schemes()
        if schemes:
            out.append(StudioOption('scheme', 'ثيم ألوان جاهز', 'نظام ألوان كامل من السكن: لون التمييز مع خلفية متناسقة.',
                                    [_v('— اختر —')] + [_v(l, actions, _swatch(a) if a else '') for l, a, actions in schemes]))
        colours = dict((n, (t, p)) for n, t, p in o.colour_settings())
        if 'focuscolor.name' in colours:
            out.append(self._colour_option('accent', 'focuscolor.name', 'لون التمييز',
                                           'لون العنصر المحدد في كل السكن.', colours['focuscolor.name'][1]))
        for name, (title, pal) in colours.items():
            if name != 'focuscolor.name':
                out.append(self._colour_option('colour:' + name, name, title, 'إعداد السكن: %s' % name, pal))
        bgs = o.backgrounds()
        if bgs:
            cur = o.current_string('Background.Image')
            vals = [_v('الافتراضي', '')] + [_v(l.replace(' (ضبابي)', ''), p, '', p) for l, p in bgs]
            out.append(StudioOption('background', 'خلفية الرئيسية', '%d خلفية من السكن.' % len(bgs), vals,
                                    next((i for i, v in enumerate(vals) if v[1] == cur), 0)))
        dialogs = o.dialog_backgrounds()
        if dialogs:
            cur = o.current_string(o.DIALOG_IMAGE)
            vals = [_v(l, v) for l, v in dialogs]
            out.append(StudioOption('dialog', 'خلفية النوافذ والقوائم', 'لون خلفية النوافذ المنبثقة والقوائم.', vals,
                                    next((i for i, v in enumerate(vals) if v[1] == cur), 0)))
        toggles = [('TMDbHelper.EnableBlur', True, 'تمويه الخلفية (Blur)')] + \
            [(k, w, t) for k, w, t in self.ctx.skin.light_settings() if k != 'TMDbHelper.EnableBlur']
        for name, wanted, title in toggles:
            if not o.has_bool(name):
                continue
            on = self.kodi.cond('Skin.HasSetting(%s)' % name) == wanted
            out.append(StudioOption('bool:' + name, title, 'إعداد السكن: %s' % name,
                                    [_v('لا', not wanted), _v('نعم', wanted)], 1 if on else 0))
        styles = self.ctx.skin.widget_styles() if self.ctx.skin.supports_menus else []
        if styles:
            out.append(StudioOption('widget_style', 'نمط عرض الودجات', 'شكل صفوف الرئيسية. يُطبَّق عند «تطبيق».',
                                    [_v('بدون تغيير')] + [_v(st, st) for st in styles], 0, LATER))
        zoom = self.kodi.get_setting('lookandfeel.skinzoom')
        if zoom is not None:
            zs = [-10, -6, -2, 0, 2, 4, 6, 8, 10, 12, 16, 20]
            vals = [_v('%+d%%' % z if z else '0% (الأصلي)', z) for z in zs]
            out.append(StudioOption('zoom', 'حجم الواجهة والخطوط', 'يُطبَّق عند «تطبيق» (يعيد كودي تحميل السكن).', vals,
                                    zs.index(zoom) if zoom in zs else 3, LATER))
        for sid, title, opts in o.kodi_looks():
            cur = self.kodi.get_setting(sid)
            vals = [_v(l, v) for l, v in opts]
            out.append(StudioOption('kodi:' + sid, title, 'يُطبَّق عند «تطبيق» (يعيد كودي تحميل السكن).', vals,
                                    next((i for i, v in enumerate(vals) if v[1] == cur), 0), LATER))
        return out

    def _colour_option(self, key, name, title, desc, skin_palette):
        vals = [_v('الافتراضي', '', 'FFFFFFFF')]
        seen = set([''])
        for l, h in list(skin_palette) + [('نجد: %s' % l, h) for l, h in NAJD_PALETTE]:
            if h not in seen:
                seen.add(h)
                vals.append(_v(l, h, _swatch(h)))
        cur = self.o.current_string(name)
        idx = next((i for i, v in enumerate(vals) if v[1] == (cur or '').lower()), 0)
        if cur and idx == 0:
            vals.insert(1, _v('لونك الحالي #%s' % cur[2:].upper(), cur.lower(), _swatch(cur)))
            idx = 1
        opt = StudioOption(key, title, desc, vals, idx)
        opt.setting = name
        return opt

    # ------------------------------------------------------------ changing
    def option(self, key):
        return next((o for o in self.options if o.key == key), None)

    def commands(self, opt):
        p = opt.payload
        if opt.key == 'scheme':
            return list(p or [])
        if opt.key == 'accent':
            return self.o.accent_commands(p)
        if opt.key.startswith('colour:'):
            return ['Skin.SetString(%s,%s)' % (opt.setting, p) if p else 'Skin.Reset(%s)' % opt.setting]
        if opt.key == 'background':
            return ['Skin.SetString(Background.Image,%s)' % p if p else 'Skin.Reset(Background.Image)']
        if opt.key == 'dialog':
            return ['Skin.SetString(%s,%s)' % (self.o.DIALOG_IMAGE, p) if p else 'Skin.Reset(%s)' % self.o.DIALOG_IMAGE]
        if opt.key.startswith('bool:'):
            name = opt.key[5:]
            return ['Skin.SetBool(%s)' % name if p else 'Skin.Reset(%s)' % name]
        return []

    def _remember(self, cmds):
        for cmd in cmds:
            m = _SKIN_CMD.match(cmd)
            if m:
                name = split_args(m.group(2))[0]
                if name not in self.session:
                    self.session[name] = {'bool': self.kodi.cond('Skin.HasSetting(%s)' % name),
                                          'string': self.kodi.info('Skin.String(%s)' % name)}

    def choose(self, opt, index):
        """Select a value. Live options are applied right away; the others wait for apply()."""
        if not opt.values:
            return
        opt.index = index % len(opt.values)
        if opt.mode == LIVE:
            cmds = self.commands(opt)
            if cmds:
                self._remember(cmds)
                LookChanger(self.ctx).run(cmds, 'صمم ثيمك: %s ← %s' % (opt.title, opt.label))
                self.changes += 1
                if opt.key == 'scheme':
                    self._resync()

    def step(self, opt, delta):
        self.choose(opt, opt.index + delta)

    def _resync(self):
        """A scheme changes several settings at once: show their new values on the other rows."""
        for opt in self.options:
            if opt.key == 'accent' or opt.key.startswith('colour:'):
                cur = (self.o.current_string(opt.setting) or '').lower()
                opt.index = next((i for i, v in enumerate(opt.values) if v[1] == cur), opt.index)
            elif opt.key == 'background':
                cur = self.o.current_string('Background.Image')
                opt.index = next((i for i, v in enumerate(opt.values) if v[1] == cur), opt.index)
            elif opt.key == 'dialog':
                cur = self.o.current_string(self.o.DIALOG_IMAGE)
                opt.index = next((i for i, v in enumerate(opt.values) if v[1] == cur), opt.index)

    # ------------------------------------------------------------ pending, cancel, apply
    def pending(self):
        """Deferred options whose chosen value differs from the current one: [(option, payload)]."""
        out = []
        for opt in self.options:
            if opt.mode != LATER:
                continue
            if opt.key == 'widget_style' and opt.index > 0:
                out.append((opt, opt.payload))
            elif opt.key == 'zoom' and opt.payload != self.kodi.get_setting('lookandfeel.skinzoom'):
                out.append((opt, opt.payload))
            elif opt.key.startswith('kodi:') and opt.payload != self.kodi.get_setting(opt.key[5:]):
                out.append((opt, opt.payload))
        return out

    @property
    def dirty(self):
        return bool(self.session) or bool(self.pending())

    def cancel(self):
        """Put every live change back as it was when the designer opened."""
        for name, was in self.session.items():
            if was.get('string'):
                self.kodi.builtin('Skin.SetString(%s,%s)' % (name, was['string']))
            elif was.get('bool'):
                self.kodi.builtin('Skin.SetBool(%s)' % name)
            else:
                self.kodi.builtin('Skin.Reset(%s)' % name)
        if self.session:
            self.ctx.changes.add('look', 'صمم ثيمك: إلغاء %d تغيير' % len(self.session))
        n = len(self.session)
        self.session = {}
        self.options = self._build()
        return n

    def widget_style_editors(self, style):
        from resources.lib.menus.model import Menu, MenuEditor
        eds = []
        for ref in self.ctx.skin.menus():
            ed = MenuEditor(self.ctx, ref)
            for loc, _w, _p in Menu(ref).widgets():
                ed.set(loc, 'widget_style', style)
            if ed.dirty:
                eds.append(ed)
        return eds

    def apply(self):
        """Keep the live changes and apply the deferred ones.
        Returns {'rebuild': bool, 'reload': bool, 'summary': [str]}."""
        out = {'rebuild': False, 'reload': False, 'summary': []}
        kodi_vals = {}
        for opt, payload in self.pending():
            if opt.key == 'widget_style':
                eds = self.widget_style_editors(payload)
                for ed in eds:
                    ed.save('صمم ثيمك: نمط الودجات %s' % payload)
                out['rebuild'] = bool(eds) or out['rebuild']
            elif opt.key == 'zoom':
                kodi_vals['lookandfeel.skinzoom'] = payload
            else:
                kodi_vals[opt.key[5:]] = payload
            out['summary'].append('%s: %s' % (opt.title, opt.label))
        if kodi_vals:
            LookChanger(self.ctx).set_kodi(kodi_vals, 'صمم ثيمك')
            out['reload'] = True
        if self.session:
            out['summary'].insert(0, '%d تغيير مباشر في المظهر' % len(self.session))
            self.ctx.changes.add('look', 'صمم ثيمك: اعتماد %d تغيير' % len(self.session))
        self.session = {}
        ws = self.option('widget_style')
        if ws:
            ws.index = 0                 # applied: nothing pending any more
        return out
