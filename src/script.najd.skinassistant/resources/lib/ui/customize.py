# -*- coding: utf-8 -*-
"""«تخصيص الواجهة»: change the whole look of the skin with what the installed skin offers.

Colours, colour schemes, backgrounds, Kodi colour/font/texture themes, interface size, every option in the
skin's own settings catalogue, new home sections, one style/size for all widgets, ready profiles, and
named "looks" that capture and restore the entire appearance. Every change can be undone."""
import time

from resources.lib.menus.model import Menu, MenuEditor, is_disabled
from resources.lib.ui.base import DIM, GOLD, GOOD, WARN, Row, View, action, header, info, when
from resources.lib.ux.layouts import Layouts
from resources.lib.ux.presets import ZOOM, SkinSettings, profiles
from resources.lib.ux.sections import SECTIONS, THEMES, SectionBuilder
from resources.lib.ux.skinoptions import NAJD_PALETTE, LookChanger, Looks, SkinOptions, undo_looks

COMMON_ICONS = ('film', 'tv', 'video', 'songs', 'music', 'livetv', 'addon', 'addons', 'star', 'heart', 'calendar',
                'shapes', 'folder', 'kids', 'sports', 'football', 'news', 'globe', 'world', 'search', 'playlist',
                'trophy', 'fire', 'clock', 'home', 'radio', 'pictures', 'cd', 'genre', 'recentlyadded')


def hexlabel(h):
    return '#%s' % h[2:].upper() if h and len(h) == 8 else (h or 'الافتراضي')


class CustomizeView(View):
    title = 'تخصيص الواجهة'
    hint = 'كل ما يتيحه سكنك فعلياً: الألوان، الخلفيات، الخطوط، الأقسام، الودجات وكل إعداداته. كله قابل للتراجع.'

    def rows(self):
        o = SkinOptions(self.ctx)
        kodi = self.ctx.kodi
        out = [action('صمم ثيمك — معاينة مباشرة', self.open_studio,
                      'لوحة على يسار الشاشة والرئيسية الحقيقية على يمينها: غيّر الألوان والخلفيات وشاهد النتيجة فوراً.',
                      icon='g_eye.png')]
        if self.ctx.skin.supports_menus:
            out += [header('ثيمات وأقسام جاهزة'),
                    action('ثيمات جاهزة للرئيسية (%d)' % len(THEMES), lambda: self.c.push(ThemesView(self.c)),
                           'تصميم كامل بضغطة: الأقسام وودجاتها ولونها ونمط عرضها. عائلي، آسيوي، عربي، عالمي…',
                           icon='g_magic.png'),
                    action('تطبيقات الصفحة الرئيسية', self.pick_apps,
                           'اختر التطبيقات التي تظهر في صف «تطبيقاتي» ورتّبها (ثيم «تلفزيون» و«زجاجي بشريط تطبيقات»).',
                           icon='g_widget.png'),
                    action('إضافة أقسام جاهزة', self.add_ready_sections,
                           '، '.join(v[0] for v in SECTIONS.values()), icon='g_plus.png')]
        out.append(header('الألوان والمظهر'))
        schemes = o.schemes()
        if schemes:
            out.append(action('ثيمات الألوان الجاهزة (%d)' % len(schemes), lambda: self.pick_scheme(o),
                              'أنظمة ألوان كاملة من السكن نفسه: لون التمييز مع خلفية متناسقة.', icon='g_magic.png'))
        for name, title, palette in o.colour_settings():
            cur = o.current_string(name)
            out.append(Row(title, hexlabel(cur), 'إعداد السكن: %s' % name, 'g_magic.png', ('FF' + cur[2:]) if cur else '',
                           click=(lambda n=name, t=title, p=palette: self.pick_colour(n, t, p))))
        bgs = o.backgrounds()
        if bgs:
            cur = o.current_string('Background.Image')
            out.append(Row('خلفية السكن', cur.split('/')[-1].rsplit('.', 1)[0] if cur else 'الافتراضي',
                           '%d خلفية متاحة في السكن' % len(bgs), 'g_layout.png', '',
                           click=lambda: self.pick_background(bgs)))
        for sid, title, opts in o.kodi_looks():
            cur = kodi.get_setting(sid)
            label = next((l for l, v in opts if v == cur), cur or '—')
            out.append(Row(title, label, 'إعداد كودي (%s). تغييره يعيد تحميل السكن.' % sid, 'g_layout.png', '',
                           click=(lambda s=sid, t=title, op=opts: self.pick_kodi(s, t, op))))
        zoom = kodi.get_setting(ZOOM)
        out.append(Row('حجم الواجهة والخطوط', '%s%%' % zoom if zoom is not None else '—',
                       'يكبّر أو يصغّر كل عناصر السكن وخطوطه معاً.', 'g_zoom.png', '', click=self.zoom))

        if self.ctx.skin.supports_menus:
            out.append(header('الرئيسية والقوائم'))
            out.append(action('إضافة قسم مخصص للرئيسية', self.add_section,
                              'قسم باسمك وأيقونتك، مع ودجات تختارها بنفسك.', icon='g_plus.png'))
            styles = self.ctx.skin.widget_styles()
            if styles:
                out.append(action('نمط عرض موحّد لكل الودجات', lambda: self.bulk('widget_style', styles),
                                  'بوستر، أفقي، مربع… يغيّر شكل كل صفوف الرئيسية مرة واحدة.', icon='g_widget.png'))
            if self.ctx.skin.supports_widget_limit():
                out.append(action('عدد عناصر موحّد لكل الودجات',
                                  lambda: self.bulk('widget_limit', ['10', '15', '20', '25', '30', '40', '50']),
                                  icon='g_widget.png'))
            out.append(action('تعديل القوائم والأقسام', lambda: self.c.goto('home'), icon='g_menu.png'))

        cat = o.catalog()
        if cat:
            out.append(header('كل إعدادات السكن (%d)' % sum(len(i) for _t, i in cat)))
            for title, items in cat:
                out.append(Row(title, '%d إعداد' % len(items), '، '.join(i.label for i in items[:6]), 'g_settings.png', '',
                               click=(lambda t=title, it=items: self.c.push(SkinSettingsView(self.c, t, it)))))

        out.append(header('أوضاع جاهزة'))
        for pid, title, desc, pairs, kodi_vals in profiles(self.ctx):
            out.append(action(title, (lambda p=pairs, k=kodi_vals, t=title: self.apply_profile(p, k, t)), desc,
                              icon='g_magic.png'))
        if self.ctx.skin.light_settings():
            out.append(Row('خفة الحركة والمؤثرات', '%d خيار' % len(self.ctx.skin.light_settings()),
                           'خيارات تقليل الحركات والتمرير والخلفيات المتحركة الموجودة في سكنك.', 'g_toggle.png', '',
                           click=lambda: self.c.push(LightView(self.c))))

        out.append(header('مظاهري المحفوظة'))
        out.append(action('حفظ المظهر الحالي باسم…', self.save_look,
                          'يحفظ كل إعدادات السكن والألوان والخطوط والحجم لترجع لها بضغطة.', icon='g_save.png'))
        for look in Looks(self.ctx).list():
            out.append(Row(look.get('name'), when(look.get('time')),
                           '%d إعداد مفعّل  •  %d قيمة نصية  •  %s %s' % (
                               len(look.get('bools', [])), len([v for v in look.get('strings', {}).values() if v]),
                               self.ctx.skin.name, look.get('skin_version', '')), 'g_layout.png', GOLD,
                           click=(lambda l=look: self.look_menu(l))))
        pending = self.pending()
        if pending:
            out.append(header('التراجع'))
            out.append(action('التراجع عن كل تغييرات المظهر (%d)' % pending, self.undo,
                              'يعيد كل إعداد غيّرته الإضافة إلى قيمته قبلها.', icon='g_undo.png'))
        return out

    def open_studio(self):
        """The designer needs the real home screen behind it, so this window closes first."""
        self.c.after_close = 'studio'
        self.c.close()

    # ---------- helpers ----------
    def pending(self):
        ss = SkinSettings(self.ctx)
        return ss.pending_undo() + len(ss._undo().get('looks', {}).get(self.ctx.skin.id, {}))

    def run(self, commands, reason):
        done, skipped = LookChanger(self.ctx).run(commands, reason)
        self.d.notify('طُبّق: %s' % reason if done else 'لم يتغير شيء')
        self.c.refresh()
        return done

    # ---------- colours ----------
    def pick_scheme(self, o):
        schemes = o.schemes()
        n = self.d.select('ثيمات الألوان', [(l, hexlabel(a) if a else '') for l, a, _x in schemes])
        if n >= 0:
            self.run(schemes[n][2], 'ثيم الألوان «%s»' % schemes[n][0])

    def pick_colour(self, name, title, palette):
        opts = [('ألوان السكن: %s' % l, hexlabel(h), h) for l, h in palette]
        opts += [('ألوان نجد: %s' % l, hexlabel(h), h) for l, h in NAJD_PALETTE]
        opts += [('لون مخصص (أدخل الرمز)', 'مثال: E9B949', 'custom'), ('إرجاع اللون الافتراضي', '', 'reset')]
        n = self.d.select(title, [(a, b) for a, b, _c in opts])
        if n < 0:
            return
        value = opts[n][2]
        if value == 'custom':
            txt = self.d.input('رمز اللون (6 خانات)', '')
            txt = (txt or '').strip().lstrip('#')
            if len(txt) == 6:
                txt = 'ff' + txt
            if len(txt) != 8 or any(ch not in '0123456789abcdefABCDEF' for ch in txt):
                return self.d.ok('', 'رمز لون غير صحيح. اكتب 6 خانات مثل E9B949.')
            value = txt.lower()
        cmd = 'Skin.Reset(%s)' % name if value == 'reset' else 'Skin.SetString(%s,%s)' % (name, value)
        self.run([cmd], '%s: %s' % (title, hexlabel(value) if value != 'reset' else 'الافتراضي'))

    def pick_background(self, bgs):
        opts = [('الخلفية الافتراضية', '', '')] + [(l, p.split('extras/backgrounds/')[-1], p) for l, p in bgs]
        n = self.d.select('خلفية السكن', opts)
        if n == 0:
            self.run(['Skin.Reset(Background.Image)'], 'الخلفية الافتراضية')
        elif n > 0:
            self.run(['Skin.SetString(Background.Image,%s)' % opts[n][2]], 'الخلفية «%s»' % opts[n][0])

    def pick_kodi(self, sid, title, opts):
        cur = self.ctx.kodi.get_setting(sid)
        n = self.d.select(title, [l for l, _v in opts], next((i for i, (_l, v) in enumerate(opts) if v == cur), -1))
        if n < 0 or opts[n][1] == cur:
            return
        if not self.d.yesno(title, 'تطبيق «%s»؟ سيعيد كودي تحميل السكن وتُغلق النافذة.' % opts[n][0]):
            return
        LookChanger(self.ctx).set_kodi({sid: opts[n][1]}, title)
        self.c.close()

    def zoom(self):
        values = [-10, -6, -2, 0, 2, 4, 6, 8, 10, 12, 16, 20]
        cur = self.ctx.kodi.get_setting(ZOOM)
        n = self.d.select('حجم الواجهة', ['%+d%%' % v if v else '0% (الأصلي)' for v in values],
                          values.index(cur) if cur in values else -1)
        if n >= 0:
            SkinSettings(self.ctx).apply_kodi({ZOOM: values[n]}, 'حجم الواجهة')
            self.c.refresh()

    # ---------- sections and widgets ----------
    def pick_icon(self):
        icons = SkinOptions(self.ctx).icons()
        if not icons:
            return ''
        common = [i for i in icons if i[0].lower() in COMMON_ICONS]
        opts = [(l, '', p) for l, p in common] + [('كل الأيقونات (%d)…' % len(icons), '', '')]
        n = self.d.select('أيقونة القسم', opts)
        if n < 0:
            return None
        if n == len(opts) - 1:
            k = self.d.select('كل الأيقونات', [(l, '', p) for l, p in icons])
            return icons[k][1] if k >= 0 else None
        return opts[n][2]

    def pick_widgets(self):
        """Choose widget sources one by one until the user stops. Returns a list of widget items."""
        items = []
        while len(items) < 12:
            if items and not self.d.yesno('الودجات', 'أُضيف %d ودجت. إضافة ودجت آخر؟' % len(items)):
                break
            picked = self.c.pick_path(widget=True)
            if not picked:
                break
            items.append({'label': picked[0], 'path': picked[1], 'target': picked[2]})
        return items

    def add_section(self):
        skin = self.ctx.skin
        name = self.d.input('اسم القسم الجديد', '')
        if not name:
            return
        icon = self.pick_icon()
        if icon is None:
            return
        widgets = self.pick_widgets()
        if skin.family == 'arctic_fuse_3':
            return self._add_hub(name, icon, widgets)
        main = next((r for r in skin.menus() if r.main), None)
        if not main:
            return self.d.ok('', 'لم أجد القائمة الرئيسية في هذا السكن.')
        picked = self.c.pick_path(widget=False)
        ed = MenuEditor(self.ctx, main)
        item = {'label': name, 'icon': icon, 'path': picked[1] if picked else '', 'target': picked[2] if picked else ''}
        if widgets:
            item['widgets'] = widgets
        ed.add(None, None, item)
        self.c.commit(ed)
        self.c.refresh()

    def _add_hub(self, name, icon, widgets):
        hubs_ref = self.c.ref_by_name('hubs')
        ed = MenuEditor(self.ctx, hubs_ref)
        free = [(i, h) for i, h in enumerate(ed.items) if isinstance(h, dict) and is_disabled(h) and h.get('window')]
        if not free:
            return self.d.ok('', 'كل خانات الأقسام في Arctic Fuse 3 مستخدمة. احذف أو أخفِ قسماً لتفريغ خانة.')
        i, h = free[0]
        if len(free) > 1:
            n = self.d.select('اختر خانة القسم', ['الخانة %s (حالياً: %s)' % (x.get('slot') or x.get('window'),
                                                                          ed.label(x)) for _i, x in free])
            if n < 0:
                return
            i, h = free[n]
        ed.set((i,), 'label', name)
        if icon:
            ed.set((i,), 'icon', icon)
        ed.set_disabled((i,), False)
        eds = [ed]
        if widgets:
            wref = self.c.ref_by_name('%swidgets' % h['window'])
            if wref:
                wed = MenuEditor(self.ctx, wref)
                for w in widgets:
                    wed.add(None, None, w)
                eds.append(wed)
        text = '[CR][CR]'.join(e.preview() for e in eds)
        if not self.d.yesno('إضافة القسم «%s»' % name, text + '[CR][CR]تطبيق؟', yes='تطبيق', no='إلغاء'):
            return
        for e in eds:
            e.save('إضافة القسم «%s»' % name)
        self.d.notify('أُضيف القسم «%s»' % name)
        self.c.ask_rebuild()
        self.c.refresh()

    def bulk(self, key, values):
        title = 'نمط العرض' if key == 'widget_style' else 'عدد العناصر'
        opts = ['الافتراضي'] + list(values)
        n = self.d.select('%s لكل الودجات' % title, opts)
        if n < 0:
            return
        value = '' if n == 0 else opts[n]
        eds, count = [], 0
        for ref in self.ctx.skin.menus():
            ed = MenuEditor(self.ctx, ref)
            for loc, _w, _p in Menu(ref).widgets():
                ed.set(loc, key, value)
                count += 1
            if ed.dirty:
                eds.append(ed)
        if not eds:
            return self.d.ok('', 'كل الودجات على هذا الإعداد مسبقاً.')
        if not self.d.yesno(title, 'تطبيق «%s» على %d ودجت في %d قائمة؟[CR]تُحفظ نسخة احتياطية من كل قائمة.' % (
                opts[n], count, len(eds)), yes='تطبيق', no='إلغاء'):
            return
        for ed in eds:
            ed.save('%s موحّد: %s' % (title, opts[n]))
        self.d.notify('طُبّق على %d ودجت' % count)
        self.c.ask_rebuild()
        self.c.refresh()

    def pick_apps(self):
        from resources.lib.ux.apps import Apps, installed
        apps = installed(self.ctx.kodi)
        if not apps:
            return self.d.ok('', 'لا توجد إضافات فيديو أو برامج مثبتة تُفتح كقائمة.')
        store = Apps(self.ctx)
        chosen = store.chosen()
        picked = self.d.multiselect('اختر تطبيقاتك (%d مثبت)' % len(apps),
                                    [(name, '✓ مختار' if aid in chosen else '', icon) for aid, name, icon, _f in apps])
        if not picked:
            return
        ids = [apps[i][0] for i in picked]
        names = dict((a[0], a[1]) for a in apps)
        order = []
        while len(ids) > 1 and self.d.yesno('الترتيب', 'رتّب التطبيقات بنفسك؟[CR]لا = بالترتيب الأبجدي', yes='رتّب', no='لا'):
            while ids:
                n = self.d.select('التطبيق رقم %d' % (len(order) + 1), [names[i] for i in ids] + ['الباقي كما هو'])
                if n < 0 or n == len(ids):
                    break
                order.append(ids.pop(n))
            break
        store.save(order + ids)
        self.ctx.skin.reload_widgets()
        self.d.notify('حُفظت %d تطبيقات' % len(order + ids))

    def add_ready_sections(self):
        b = SectionBuilder(self.ctx)
        ids = [sid for sid in SECTIONS if b.available(sid)]
        if not ids:
            return self.d.ok('', 'الأقسام الجاهزة تحتاج إضافة TMDb Helper مفعّلة (يثبّتها Arctic Fuse عادةً).')
        picked = self.d.multiselect('اختر الأقسام', [(SECTIONS[i][0], '%d ودجت' % len(b.widgets(i)), b.icon(i))
                                                    for i in ids])
        if not picked:
            return
        chosen = [ids[i] for i in picked]
        placement = 'sections'
        if b.af3:
            n = self.d.select('أين تضعها؟', [('أقسام مستقلة في الشريط الرئيسي', 'المتاح: %d خانة' % b.free_slots()),
                                              ('صفوف في الصفحة الرئيسية', 'ثلاثة صفوف لكل قسم، بلا حد')])
            if n < 0:
                return
            placement = 'rows' if n == 1 else 'sections'
        try:
            eds = b.add_sections(chosen, placement)
        except ValueError as exc:
            return self.d.ok('', str(exc))
        self.c.commit_many(eds, 'إضافة الأقسام: %s' % '، '.join(SECTIONS[i][0] for i in chosen))

    # ---------- profiles, looks, undo ----------
    def apply_profile(self, pairs, kodi_vals, title):
        ss = SkinSettings(self.ctx)
        changed = ss.apply(pairs, title) + ss.apply_kodi(kodi_vals, title)
        self.d.notify('طُبّق: %s (%d تغيير)' % (title, len(changed)) if changed else 'الإعدادات مطبّقة مسبقاً')
        self.c.refresh()

    def save_look(self):
        name = self.d.input('اسم المظهر', time.strftime('مظهري %Y-%m-%d'))
        if name:
            Looks(self.ctx).save(name)
            self.d.notify('حُفظ المظهر «%s»' % name)
            self.c.refresh()

    def look_menu(self, look):
        n = self.d.select(look.get('name'), ['تطبيق هذا المظهر', 'حذفه'])
        if n == 0:
            if self.d.yesno('تطبيق المظهر', 'إرجاع كل إعدادات السكن والألوان والخطوط إلى «%s»؟[CR]'
                            'يمكنك التراجع بعدها من «التراجع عن كل تغييرات المظهر».' % look.get('name')):
                count = Looks(self.ctx).apply(look)
                self.d.notify('طُبّق المظهر (%d إعداد)' % count)
                self.c.refresh()
        elif n == 1 and self.d.yesno('حذف', 'حذف المظهر «%s»؟' % look.get('name')):
            Looks(self.ctx).delete(look)
            self.c.refresh()

    def undo(self):
        if self.d.yesno('التراجع', 'إعادة كل إعدادات المظهر التي غيّرتها الإضافة إلى قيمها السابقة؟'):
            n = undo_looks(self.ctx) + len(SkinSettings(self.ctx).undo_all())
            self.d.notify('أُعيد %d إعداد' % n)
            self.c.refresh()


class SkinSettingsView(View):
    """One category of the skin's own settings, as on/off rows and buttons."""

    def __init__(self, c, title, items):
        View.__init__(self, c)
        self.title = 'إعدادات السكن: %s' % title
        self.hint = 'من قائمة إعدادات السكن نفسه. الخيارات التي تفتح نافذة من السكن تُغلق المساعد أولاً.'
        self.items = items

    def rows(self):
        o = SkinOptions(self.ctx)
        out = []
        for it in self.items:
            on = o.is_on(it)
            if on is not None:
                label2, color, icon = ('مفعّل', GOOD, 'g_check.png') if on else ('غير مفعّل', DIM, 'g_toggle.png')
            elif it.opens_window:
                label2, color, icon = 'يفتح إعداد السكن', '', 'g_play.png'
            elif it.string_setting:
                label2, color, icon = o.current_string(it.string_setting) or 'الافتراضي', GOLD, 'g_sort.png'
            else:
                label2, color, icon = '', '', 'g_play.png'
            out.append(Row(it.label, label2, it.desc or '', icon, color, click=(lambda x=it: self.press(x))))
        return out or [info('لا توجد إعدادات', '', '', WARN)]

    def press(self, it):
        o = SkinOptions(self.ctx)
        cmds = o.commands_for(it)
        if not cmds:
            return
        if it.opens_window:
            if not self.d.yesno(it.label, 'سيُغلق المساعد ويفتح هذا الإعداد في السكن. متابعة؟'):
                return
            self.c.close()
            LookChanger(self.ctx).run(cmds, 'إعداد السكن: %s' % it.label)
            return
        LookChanger(self.ctx).run(cmds, 'إعداد السكن: %s' % it.label)
        self.c.refresh()


class LightView(View):
    title = 'خفة الحركة والمؤثرات'
    hint = 'خيارات موجودة فعلاً في سكنك. اضغط للتبديل.'

    def rows(self):
        ss = SkinSettings(self.ctx)
        out = []
        for name, wanted, title in self.ctx.skin.light_settings():
            on = ss.state(name) == wanted
            out.append(Row(title, 'مطبّق' if on else 'غير مطبّق', 'إعداد السكن: %s' % name, 'g_toggle.png',
                           GOOD if on else DIM, click=(lambda n=name, w=wanted, t=title, o=on: self.toggle(n, w, t, o))))
        return out

    def toggle(self, name, wanted, title, on):
        SkinSettings(self.ctx).apply([(name, (not wanted) if on else wanted)], title)
        self.c.refresh()


class ThemesView(View):
    title = 'ثيمات جاهزة للرئيسية'
    hint = 'كل ثيم يبني الأقسام وودجاتها ويغيّر اللون ونمط العرض. تُحفظ رئيسيتك الحالية كتخطيط قبل التطبيق.'

    def rows(self):
        b = SectionBuilder(self.ctx)
        out = []
        if not b.tmdb_ok:
            out.append(info('TMDb Helper غير مفعّلة', '', 'الثيمات التي تعتمد على الإنترنت تحتاجها؛ «مكتبتي فقط» يعمل بدونها.',
                            WARN))
        for tid, title, desc, ids, accent, style in THEMES:
            ok = [i for i in ids if b.available(i)]
            names = '، '.join(SECTIONS[i][0] for i in ids)
            _c, _k, summary = b.theme_look(tid)
            out.append(Row(title, '%d أقسام' % len(ok), '%s\nالأقسام: %s  •  العرض: %s\n%s' % (
                desc, names, style or 'حسب الصف', '  •  '.join(summary)), 'g_layout.png', 'FF' + accent[2:] if ok else DIM,
                click=(lambda t=tid: self.apply(t)) if ok else None))
        return out

    def apply(self, tid):
        b = SectionBuilder(self.ctx)
        title = b.theme(tid)[1]
        try:
            eds = b.theme_editors(tid)
        except ValueError as exc:
            return self.d.ok('', str(exc))
        cmds, kodi_vals, summary = b.theme_look(tid)
        Layouts(self.ctx).save('قبل الثيم «%s» %s' % (title, time.strftime('%H:%M')))
        Looks(self.ctx).save('قبل الثيم «%s» %s' % (title, time.strftime('%H:%M')))
        eds = eds + [_LookNote(summary)]
        if self.c.commit_many(eds, 'الثيم «%s»' % title, rebuild=False):
            LookChanger(self.ctx).run(cmds, 'مظهر الثيم «%s»' % title)
            LookChanger(self.ctx).set_kodi(kodi_vals, 'مظهر الثيم «%s»' % title)
            self.c.ask_rebuild()


class _LookNote(object):
    """Shows the theme's look changes in the same confirmation as its menus (saves nothing itself)."""

    class _Ref(object):
        title = 'المظهر'

    def __init__(self, lines):
        self.ref = self._Ref()
        self.lines = lines
        self.dirty = bool(lines)

    def preview(self):
        return '[CR]'.join('  - %s' % l for l in self.lines)

    def save(self, reason=None):
        return None
