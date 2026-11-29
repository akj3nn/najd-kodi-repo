# -*- coding: utf-8 -*-
"""What the window shows and what each row does — independent of Kodi's window classes.

The window (ui.window) only renders `Row`s and forwards clicks. Every row action here calls the
engines (diagnostics, repair, menus, widgets, backups, presets); none is decorative."""
import os
import time

from resources.lib.core.issues import SEVERITY_COLOR, SEVERITY_LABEL, CRITICAL, HIGH
from resources.lib.diagnostics.checks import CATEGORY_LABEL, QUICK_CHECKS
from resources.lib.diagnostics.engine import DiagnosticEngine
from resources.lib.menus.model import MenuEditor, Menu, get, is_disabled, walk
from resources.lib.repair.engine import RepairEngine
from resources.lib.ui import paths as P
from resources.lib.ux.layouts import Layouts
from resources.lib.ux.presets import SkinSettings, profiles, ZOOM
from resources.lib.widgets.inspector import (BROKEN, STATUS_COLOR, STATUS_LABEL, Inspector, collect,
                                             source_of, plugin_id)

GOOD, WARN, BAD, DIM, GOLD = 'FF5CCB8A', 'FFE9B949', 'FFE5484D', 'FF8CA9B8', 'FFE9B949'


def when(ts):
    return time.strftime('%Y-%m-%d %H:%M', time.localtime(ts)) if ts else '—'


class Row(object):
    def __init__(self, label, label2='', desc='', icon='', color='', click=None, menu=None, kind='item'):
        self.label = label
        self.label2 = label2
        self.desc = desc
        self.icon = icon
        self.color = color
        self.click = click
        self.menu = menu
        self.kind = kind          # 'action' | 'item' | 'info' | 'header'


def action(label, click, desc='', label2='', icon='g_play.png'):
    return Row(label, label2, desc, icon, GOLD, click, kind='action')


def info(label, label2='', desc='', color=DIM, icon='g_info.png'):
    return Row(label, label2, desc, icon, color, kind='info')


def header(label):
    return Row(label, kind='header')


class View(object):
    title = ''
    hint = ''

    def __init__(self, c):
        self.c = c
        self.ctx = c.ctx
        self.d = c.d

    def rows(self):
        return []

    def leave(self):
        """Called on Back. Return False to stay in this view."""
        return True


# ======================================================================== dashboard
class DashboardView(View):
    title = 'لوحة التحكم'
    hint = 'نظرة سريعة على حالة السكن. ابدأ بالفحص السريع.'

    def rows(self):
        ctx, skin = self.ctx, self.ctx.skin
        kv = ctx.kodi.kodi_version()
        rep = DiagnosticEngine(ctx).last()
        out = [header('النظام'),
               info('كودي', '%s %s' % (kv['major'] or '?', kv['name']), kv['full']),
               info('السكن', '%s  %s' % (skin.name, skin.version), skin.id),
               info('مستوى الدعم', skin.family_title,
                    'إدارة كاملة للقوائم والودجات' if skin.supports_menus else 'فحص الملفات والإضافات والسجل فقط',
                    GOOD if skin.supports_menus else WARN)]
        out.append(header('آخر فحص'))
        if rep and rep.get('skin') == skin.id:
            issues = rep['issues']
            crit = len([i for i in issues if i.severity in (CRITICAL, HIGH)])
            safe = len([i for i in issues if i.auto_safe])
            out.append(info('وقت الفحص', when(rep['time']), 'فحص جزئي' if rep.get('partial') else 'فحص شامل'))
            out.append(info('المشاكل', '%d  (%d مهمة)' % (len(issues), crit), '',
                            BAD if crit else (WARN if issues else GOOD)))
            if safe:
                out.append(action('إصلاح المشاكل الآمنة تلقائياً (%d)' % safe, self.c.auto_fix,
                                  'يصلح فقط ما يمكن التراجع عنه، مع نسخة احتياطية قبل أي تعديل.', icon='g_wrench.png'))
        else:
            out.append(info('لم يُفحص السكن بعد', '', 'اضغط «فحص سريع» للبدء.'))
        out.append(action('فحص سريع الآن', lambda: self.c.run_scan(quick=True),
                          'القوائم والودجات والإضافات وملف الرئيسية — بدون تشغيل الودجات.', icon='g_search.png'))
        if skin.supports_menus:
            ws = collect(skin)
            ins = Inspector(ctx)
            broken = len([w for w in ws if ins.last(w)['status'] in BROKEN])
            out.append(header('الودجات'))
            out.append(info('عدد الودجات', str(len(ws)), '%d مخفي' % len([w for w in ws if w.disabled])))
            out.append(info('معطلة في آخر اختبار', str(broken), '', BAD if broken else GOOD))
            out.append(action('اختبار كل الودجات', self.c.test_all_widgets, 'يشغّل كل ودجت ويعدّ عناصره.',
                              icon='g_widget.png'))
        out.append(header('الحماية'))
        out.append(info('النسخ الاحتياطية', str(len(ctx.backups.list())), 'تُنشأ تلقائياً قبل كل تعديل.'))
        return out


# ======================================================================== scan
class ScanView(View):
    title = 'فحص السكن'
    hint = 'الفحص يقرأ فقط ولا يغيّر شيئاً. اضغط على أي مشكلة لعرض تفاصيلها وإصلاحها.'

    def rows(self):
        out = [action('فحص شامل', lambda: self.c.run_scan(quick=False),
                      'كل ما في الفحص السريع + ملفات XML للسكن + تحليل سجل كودي + الأداء.', icon='g_search.png'),
               action('فحص سريع', lambda: self.c.run_scan(quick=True), 'القوائم والودجات والإضافات وملف الرئيسية.',
                      icon='g_search.png')]
        rep = DiagnosticEngine(self.ctx).last()
        if not rep or rep.get('skin') != self.ctx.skin.id:
            return out + [info('لا توجد نتائج بعد')]
        issues = rep['issues']
        out.append(header('النتائج — %s  (%d)' % (when(rep['time']), len(issues))))
        if not issues:
            out.append(info('لم تُكتشف مشاكل', '', 'السكن سليم حسب آخر فحص.', GOOD, 'g_check.png'))
        if rep.get('failed_checks'):
            out.append(info('فحوص لم تكتمل', '، '.join(rep['failed_checks']), 'راجع سجل كودي لمعرفة السبب.', WARN))
        for it in issues:
            out.append(self.c.issue_row(it))
        return out


class RepairView(View):
    title = 'إصلاح المشاكل'
    hint = 'كل إصلاح يُسبق بنسخة احتياطية ويُسجَّل، ويمكن التراجع عنه من «النسخ الاحتياطي».'

    def rows(self):
        rep = DiagnosticEngine(self.ctx).last()
        issues = rep['issues'] if rep and rep.get('skin') == self.ctx.skin.id else []
        fixable = [i for i in issues if i.fix]
        safe = [i for i in fixable if i.auto_safe]
        out = []
        if safe:
            out.append(action('إصلاح كل المشاكل الآمنة (%d)' % len(safe), self.c.auto_fix,
                              '، '.join(sorted(set(RepairEngine(self.ctx).title(i) for i in safe))), icon='g_wrench.png'))
        out.append(action('إعادة الفحص', lambda: self.c.run_scan(quick=True), icon='g_search.png'))
        if not issues:
            return out + [info('لا توجد مشاكل معروفة', '', 'شغّل الفحص أولاً.', GOOD, 'g_check.png')]
        out.append(header('قابلة للإصلاح (%d)' % len(fixable)))
        out.extend(self.c.issue_row(i) for i in fixable)
        manual = [i for i in issues if not i.fix]
        if manual:
            out.append(header('تحتاج تدخلاً يدوياً (%d)' % len(manual)))
            out.extend(self.c.issue_row(i) for i in manual)
        return out


# ======================================================================== menus
class HomeView(View):
    title = 'إدارة Home'
    hint = 'اختر قائمة لتعديل عناصرها وترتيبها وودجاتها. التغييرات لا تُطبَّق قبل المعاينة والتأكيد.'

    def rows(self):
        skin = self.ctx.skin
        if not skin.supports_menus:
            return [info('غير متاح لهذا السكن', '', 'إدارة الرئيسية تتطلب سكناً يعتمد على Skin Variables (Arctic Fuse).',
                         WARN)]
        out = [action('اكتشاف القوائم الفارغة والمعطلة', lambda: self.c.run_scan(only=('menus', 'widgets', 'generated'),
                                                                               goto='repair'),
                      'يفحص القوائم والودجات ويعرض ما يمكن إصلاحه.', icon='g_search.png'),
               action('تطبيق التغييرات على الرئيسية الآن', self.c.ask_rebuild,
                      'يعيد توليد الرئيسية من القوائم الحالية (يُعاد تحميل السكن).', icon='g_refresh.png'),
               header('القوائم')]
        for ref in skin.menus():
            m = Menu(ref)
            n = len(m.items)
            hidden = len([i for i in m.items if isinstance(i, dict) and is_disabled(i)])
            src = {'user': 'معدّلة', 'default': 'افتراضي السكن', 'none': 'فارغة'}[m.source]
            color = BAD if m.user_error else (GOLD if ref.main else '')
            desc = '%s  •  %d عنصر%s' % (src, n, '  •  %d مخفي' % hidden if hidden else '')
            if m.user_error:
                desc = 'ملف تالف — افحص السكن لإصلاحه'
            out.append(Row(('★ ' if ref.main else '') + ref.title, '%d' % n, desc, 'g_menu.png', color,
                           click=(lambda r=ref: self.c.push(MenuEditView(self.c, r)))))
        return out


class MenuEditView(View):
    """Edit one menu (or one child list inside it). Nested views share a single MenuEditor."""

    def __init__(self, c, ref, editor=None, parent_loc=None, key=None):
        View.__init__(self, c)
        self.ref = ref
        self.ed = editor or MenuEditor(self.ctx, ref)
        self.parent_loc = parent_loc
        self.key = key
        if parent_loc is None:
            self.title = ref.title
        else:
            what = 'الودجات' if key == 'widgets' else 'القائمة الفرعية'
            self.title = '%s ← %s' % (self.ed.label(get(self.ed.items, parent_loc)), what)
        self.hint = 'اضغط على عنصر لخياراته (نقل، تعديل، إخفاء، حذف…). زر الرجوع يسأل قبل ترك تعديلات غير مطبقة.'

    @property
    def widgets_level(self):
        return self.key == 'widgets' or (self.parent_loc is None and self.ref.kind == 'widgets')

    def items(self):
        if self.parent_loc is None:
            return self.ed.items
        return get(self.ed.items, self.parent_loc).get(self.key) or []

    def loc(self, i):
        return (i,) if self.parent_loc is None else tuple(self.parent_loc) + (self.key, i)

    def rows(self):
        out = []
        if self.ed.dirty:
            out.append(action('تطبيق التغييرات (%d)' % len(self.ed.ops), self.apply,
                              'معاينة ثم حفظ مع نسخة احتياطية.', icon='g_check.png'))
            out.append(action('معاينة التغييرات', lambda: self.d.text('معاينة: %s' % self.ref.title, self.ed.preview()),
                              icon='g_eye.png'))
            out.append(action('تجاهل التعديلات', self.discard, icon='g_undo.png'))
        out.append(action('إضافة ودجت' if self.widgets_level else 'إضافة عنصر', self.add, icon='g_plus.png'))
        if self.widgets_level and self.ctx.skin.supports_widget_limit():
            out.append(action('تعيين عدد العناصر لكل الودجات هنا', self.limit_all, icon='g_widget.png'))
        items = self.items()
        if len(items) > 1:
            out.append(action('ترتيب أبجدي', self.sort_alpha, icon='g_sort.png'))
        out.append(header('العناصر (%d)' % len(items)))
        ins = Inspector(self.ctx) if self.widgets_level else None
        for i, it in enumerate(items):
            if not isinstance(it, dict):
                continue
            label = self.ed.label(it)
            hidden = is_disabled(it)
            bits = []
            if it.get('submenu'):
                bits.append('قائمة فرعية %d' % len(it['submenu']))
            if it.get('widgets'):
                bits.append('ودجات %d' % len(it['widgets']))
            if it.get('widget_style'):
                bits.append(it['widget_style'])
            if it.get('widget_limit'):
                bits.append('حد %s' % it['widget_limit'])
            status = ''
            color = DIM if hidden else ''
            if ins:
                from resources.lib.widgets.inspector import Widget
                r = ins.last(Widget(self.ref, self.loc(i), it, None))
                status = STATUS_LABEL.get(r['status'], '')
                color = STATUS_COLOR.get(r['status'], '')
            label2 = 'مخفي' if hidden else (status or '  •  '.join(bits))
            desc = (it.get('path') or 'بلا مسار') + ('' if not bits else '\n' + '  •  '.join(bits))
            out.append(Row('%d. %s' % (i + 1, label), label2, desc, 'g_widget.png' if self.widgets_level else 'g_menu.png',
                           color, click=(lambda n=i: self.item_menu(n))))
        return out

    # ---------- item actions ----------
    def item_menu(self, i):
        loc = self.loc(i)
        it = get(self.ed.items, loc)
        skin = self.ctx.skin
        opts = []
        if self.widgets_level:
            opts.append(('اختبار الودجت', lambda: self.c.test_widget_item(self.ref, loc, it)))
        if self.parent_loc is None and self.ref.kind == 'menu':
            opts.append(('القائمة الفرعية (%d)' % len(it.get('submenu') or []),
                         lambda: self.c.push(MenuEditView(self.c, self.ref, self.ed, loc, 'submenu'))))
            if skin.family != 'arctic_fuse_3' or self.ref.name != 'hubs':
                opts.append(('الودجات (%d)' % len(it.get('widgets') or []),
                             lambda: self.c.push(MenuEditView(self.c, self.ref, self.ed, loc, 'widgets'))))
        if skin.family == 'arctic_fuse_3' and self.ref.name == 'hubs' and it.get('window'):
            for suffix, what in (('submenu', 'القائمة الفرعية'), ('widgets', 'الودجات')):
                ref = self.c.ref_by_name(str(it['window']) + suffix)
                if ref:
                    opts.append(('%s للقسم' % what, lambda r=ref: self.c.push(MenuEditView(self.c, r))))
        opts += [('نقل للأعلى', lambda: self.ed.move(loc, -1)), ('نقل للأسفل', lambda: self.ed.move(loc, 1)),
                 ('نقل إلى موضع…', lambda: self.move_to(loc)), ('إعادة التسمية', lambda: self.rename(loc)),
                 ('تغيير المسار', lambda: self.change_path(loc))]
        if self.widgets_level and skin.widget_styles():
            opts.append(('نمط العرض (%s)' % (it.get('widget_style') or 'افتراضي'), lambda: self.style(loc)))
        if self.widgets_level and skin.supports_widget_limit():
            opts.append(('عدد العناصر (%s)' % (it.get('widget_limit') or 'افتراضي'), lambda: self.limit(loc)))
        if skin.supports_disabled():
            opts.append(('إظهار' if is_disabled(it) else 'إخفاء', lambda: self.ed.set_disabled(loc, not is_disabled(it))))
        opts.append(('حذف', lambda: self.delete(loc)))
        n = self.d.select(self.ed.label(it), [o[0] for o in opts])
        if n >= 0:
            opts[n][1]()
            self.c.refresh()

    def move_to(self, loc):
        n = self.d.number('الموضع الجديد (1 - %d)' % len(self.items()), loc[-1] + 1)
        if n:
            self.ed.move_to(loc, n - 1)

    def rename(self, loc):
        it = get(self.ed.items, loc)
        name = self.d.input('الاسم الجديد', self.ed.label(it))
        if name:
            self.ed.set(loc, 'label', name)

    def change_path(self, loc):
        picked = self.c.pick_path(widget=self.widgets_level, current=get(self.ed.items, loc).get('path', ''))
        if picked:
            _label, path, target = picked
            self.ed.set(loc, 'path', path)
            self.ed.set(loc, 'target', target)

    def style(self, loc):
        styles = ['افتراضي'] + self.ctx.skin.widget_styles()
        n = self.d.select('نمط العرض', styles)
        if n >= 0:
            self.ed.set(loc, 'widget_style', '' if n == 0 else styles[n])

    def _pick_limit(self):
        values = ['افتراضي', '10', '15', '20', '25', '30', '40', '50']
        n = self.d.select('عدد العناصر المعروضة', values)
        return None if n < 0 else ('' if n == 0 else values[n])

    def limit(self, loc):
        v = self._pick_limit()
        if v is not None:
            self.ed.set(loc, 'widget_limit', v)

    def limit_all(self):
        v = self._pick_limit()
        if v is None:
            return
        for i, it in enumerate(self.items()):
            if isinstance(it, dict):
                self.ed.set(self.loc(i), 'widget_limit', v)
        self.c.refresh()

    def sort_alpha(self):
        lst = self.items()
        lst.sort(key=lambda it: self.ed.label(it).lower() if isinstance(it, dict) else '')
        self.ed.ops.append('ترتيب أبجدي')
        self.c.refresh()

    def delete(self, loc):
        it = get(self.ed.items, loc)
        extra = ''
        if it.get('submenu') or it.get('widgets'):
            extra = '[CR]يحتوي على %d عنصر فرعي و%d ودجت.' % (len(it.get('submenu') or []), len(it.get('widgets') or []))
        hint = '[CR]بديل أكثر أماناً: «إخفاء».' if self.ctx.skin.supports_disabled() else ''
        if self.d.yesno('حذف', 'حذف «%s»؟%s%s' % (self.ed.label(it), extra, hint)):
            self.ed.remove(loc)

    def add(self):
        picked = self.c.pick_path(widget=self.widgets_level)
        if not picked:
            return
        label, path, target = picked
        name = self.d.input('اسم العنصر', label)
        if not name:
            return
        item = {'label': name, 'path': path, 'target': target}
        self.ed.add(None if self.parent_loc is None else self.parent_loc, self.key, item)
        self.c.refresh()

    # ---------- apply ----------
    def apply(self):
        if self.c.commit(self.ed):
            self.c.refresh()

    def discard(self):
        if self.d.yesno('تجاهل التعديلات', 'إلغاء %d تعديل لم يُطبَّق؟' % len(self.ed.ops)):
            import copy
            self.ed.items = copy.deepcopy(self.ed.original)
            self.ed.ops = []
            self.c.refresh()

    def leave(self):
        if self.parent_loc is not None or not self.ed.dirty:
            return True
        n = self.d.select('لديك %d تعديل لم يُطبَّق' % len(self.ed.ops),
                          ['تطبيق التغييرات', 'تجاهلها والخروج', 'البقاء هنا'])
        if n == 0:
            return self.c.commit(self.ed)
        return n == 1


# ======================================================================== widgets
class WidgetsView(View):
    title = 'إدارة Widgets'
    hint = 'غياب العناصر لا يعني عطلاً: «فارغ حالياً» حالة طبيعية لقوائم مثل «قيد المشاهدة».'

    def rows(self):
        skin = self.ctx.skin
        if not skin.supports_menus:
            return [info('غير متاح لهذا السكن', '', 'يتطلب سكناً يعتمد على Skin Variables.', WARN)]
        ws = collect(skin)
        ins = Inspector(self.ctx)
        counts = {}
        for w in ws:
            s = ins.last(w)['status']
            counts[s] = counts.get(s, 0) + 1
        summary = '  •  '.join('%s %d' % (STATUS_LABEL[k], v) for k, v in sorted(counts.items(), key=lambda kv: -kv[1]))
        out = [action('اختبار كل الودجات', self.c.test_all_widgets, summary, icon='g_widget.png'),
               action('إعادة تحميل الودجات', self.reload, 'يطلب من السكن جلب محتوى الودجات من جديد.', icon='g_refresh.png'),
               header('الودجات (%d)' % len(ws))]
        for w in ws:
            r = ins.last(w)
            name = self.ctx.kodi.localize(w.item.get('label', '')) or '(بدون اسم)'
            parent = self.ctx.kodi.localize(w.parent.get('label', '')) if w.parent else ''
            where = w.ref.title + (' ← %s' % parent if parent else '')
            st = STATUS_LABEL.get(r['status'], r['status'])
            if r.get('count') is not None:
                st += ' (%d)' % r['count']
            desc = ['القسم: %s' % where, 'المصدر: %s' % source_of(w.path), 'المسار: %s' % (w.raw_path or '—')]
            if r.get('time'):
                desc.append('آخر فحص: %s  •  %.1f ث' % (when(r['time']), r.get('took') or 0))
            if r.get('error'):
                desc.append('الخطأ: %s' % r['error'])
            out.append(Row(name, st, '\n'.join(desc), 'g_widget.png', STATUS_COLOR.get(r['status'], ''),
                           click=(lambda x=w: self.widget_menu(x))))
        return out

    def reload(self):
        self.ctx.skin.reload_widgets()
        self.d.notify('طُلب تحديث الودجات')

    def widget_menu(self, w):
        name = self.ctx.kodi.localize(w.item.get('label', '')) or '(بدون اسم)'
        opts = [('اختبار الآن', lambda: self.c.test_widgets([w], show=True)),
                ('إصلاح / تغيير المسار', lambda: self.edit(w, 'path')),
                ('تعديل في قائمته', lambda: self.c.push(self.c.editor_for_widget(w)))]
        if w.path and '$' not in w.path:
            opts.append(('فتح المحتوى في كودي', lambda: self.ctx.kodi.builtin(
                'ActivateWindow(Videos,"%s",return)' % w.path)))
        n = self.d.select(name, [o[0] for o in opts])
        if n >= 0:
            opts[n][1]()
            self.c.refresh()

    def edit(self, w, what):
        picked = self.c.pick_path(widget=True, current=w.raw_path)
        if not picked:
            return
        ed = MenuEditor(self.ctx, w.ref)
        loc = self.c.find_loc(ed, w)
        if loc is None:
            return self.d.ok('', 'لم يعد الودجت موجوداً في القائمة. أعد فتح القسم.')
        ed.set(loc, 'path', picked[1])
        ed.set(loc, 'target', picked[2])
        if self.c.commit(ed):
            from resources.lib.widgets.inspector import Widget
            self.c.test_widgets([Widget(w.ref, loc, get(ed.items, loc), w.parent)], show=True)


# ======================================================================== shortcuts
class ShortcutsView(View):
    title = 'إدارة الاختصارات'
    hint = 'كل عناصر القوائم ومساراتها، مع التحقق من الإضافات التي تعتمد عليها.'

    def rows(self):
        skin = self.ctx.skin
        if not skin.supports_menus:
            return [info('غير متاح لهذا السكن', '', 'يتطلب سكناً يعتمد على Skin Variables.', WARN)]
        ins = Inspector(self.ctx)
        out = [action('إضافة اختصار', self.add, icon='g_plus.png')]
        for ref in skin.menus():
            if ref.kind != 'menu':
                continue
            m = Menu(ref)
            rows = []
            for loc, it, kind, depth in walk(m.items):
                if kind == 'widgets':
                    continue
                label = self.ctx.kodi.localize(it.get('label', '')) or '(بدون اسم)'
                path = it.get('path', '') or ''
                pid = plugin_id(path[path.find('plugin://'):]) if 'plugin://' in path else None
                state, color = '', ''
                if is_disabled(it):
                    state, color = 'مخفي', DIM
                elif pid and ins.addon_state(pid) != 'enabled':
                    state, color = ('الإضافة غير مثبتة' if ins.addon_state(pid) == 'missing' else 'الإضافة معطلة'), BAD
                elif not path and not it.get('submenu') and not (ref.main and skin.family == 'arctic_fuse_3'):
                    state, color = 'بلا مسار', WARN
                rows.append(Row('%s%s' % ('    ↳ ' * depth, label), state or ('قائمة فرعية' if depth else ''),
                                'القائمة: %s\nالمسار: %s' % (ref.title, path or '—'), 'g_link.png', color,
                                click=(lambda r=ref, l=loc: self.item(r, l))))
            if rows:
                out.append(header(ref.title))
                out.extend(rows)
        return out

    def item(self, ref, loc):
        ed = MenuEditor(self.ctx, ref)
        try:
            it = get(ed.items, loc)
        except (IndexError, KeyError):
            return self.c.refresh()
        skin = self.ctx.skin
        opts = [('تغيير المسار', 'path'), ('إعادة التسمية', 'label')]
        if skin.supports_disabled():
            opts.append(('إظهار' if is_disabled(it) else 'إخفاء', 'toggle'))
        opts += [('حذف', 'delete'), ('فتح القائمة للتعديل الكامل', 'open')]
        n = self.d.select(ed.label(it), [o[0] for o in opts])
        if n < 0:
            return
        op = opts[n][1]
        if op == 'open':
            return self.c.push(MenuEditView(self.c, ref))
        if op == 'path':
            picked = self.c.pick_path(widget=False, current=it.get('path', ''))
            if not picked:
                return
            ed.set(loc, 'path', picked[1])
            ed.set(loc, 'target', picked[2])
        elif op == 'label':
            name = self.d.input('الاسم الجديد', ed.label(it))
            if not name:
                return
            ed.set(loc, 'label', name)
        elif op == 'toggle':
            ed.set_disabled(loc, not is_disabled(it))
        elif op == 'delete':
            if not self.d.yesno('حذف', 'حذف «%s»؟' % ed.label(it)):
                return
            ed.remove(loc)
        self.c.commit(ed)
        self.c.refresh()

    def add(self):
        refs = [r for r in self.ctx.skin.menus() if r.kind == 'menu']
        n = self.d.select('أضف الاختصار إلى', [r.title for r in refs])
        if n < 0:
            return
        picked = self.c.pick_path(widget=False)
        if not picked:
            return
        name = self.d.input('اسم الاختصار', picked[0])
        if not name:
            return
        ed = MenuEditor(self.ctx, refs[n])
        ed.add(None, None, {'label': name, 'path': picked[1], 'target': picked[2]})
        self.c.commit(ed)
        self.c.refresh()


# ======================================================================== customise
class CustomizeView(View):
    title = 'تخصيص الواجهة'
    hint = 'إعدادات جاهزة تم التحقق من وجودها في سكنك. يمكن التراجع عنها كلها بخطوة واحدة.'

    def rows(self):
        ss = SkinSettings(self.ctx)
        out = [header('إعدادات جاهزة')]
        for pid, title, desc, pairs, kodi_vals in profiles(self.ctx):
            out.append(action(title, (lambda p=pairs, k=kodi_vals, t=title: self.apply(p, k, t)), desc,
                              icon='g_magic.png'))
        undo = ss.pending_undo()
        if undo:
            out.append(action('التراجع عن كل التخصيصات (%d)' % undo, self.undo, 'يعيد القيم التي كانت قبل الإضافة.',
                              icon='g_undo.png'))
        zoom = self.ctx.kodi.get_setting(ZOOM)
        out.append(header('حجم الواجهة'))
        out.append(Row('تكبير الواجهة والخطوط', '%s%%' % zoom if zoom is not None else '—',
                       'إعداد كودي «تكبير السكن»؛ يكبّر كل العناصر والخطوط معاً.', 'g_zoom.png', '',
                       click=self.zoom))
        settings = self.ctx.skin.light_settings()
        if settings:
            out.append(header('خيارات خفة الحركة (موجودة في سكنك)'))
            for name, wanted, title in settings:
                on = ss.state(name) == wanted
                out.append(Row(title, 'مطبّق' if on else 'غير مطبّق', 'إعداد السكن: %s' % name, 'g_toggle.png',
                               GOOD if on else DIM, click=(lambda n=name, w=wanted, t=title, o=on: self.toggle(n, w, t, o))))
        return out

    def apply(self, pairs, kodi_vals, title):
        ss = SkinSettings(self.ctx)
        changed = ss.apply(pairs, title) + ss.apply_kodi(kodi_vals, title)
        self.d.notify('طُبّق: %s (%d تغيير)' % (title, len(changed)) if changed else 'الإعدادات مطبّقة مسبقاً')
        self.c.refresh()

    def toggle(self, name, wanted, title, on):
        SkinSettings(self.ctx).apply([(name, (not wanted) if on else wanted)], title)
        self.c.refresh()

    def zoom(self):
        values = [-10, -6, -2, 0, 2, 4, 6, 8, 10, 12, 16, 20]
        cur = self.ctx.kodi.get_setting(ZOOM)
        n = self.d.select('تكبير الواجهة', ['%+d%%' % v if v else '0% (الأصلي)' for v in values],
                          values.index(cur) if cur in values else -1)
        if n >= 0:
            SkinSettings(self.ctx).apply_kodi({ZOOM: values[n]}, 'تكبير الواجهة')
            self.c.refresh()

    def undo(self):
        if self.d.yesno('التراجع', 'إعادة كل الإعدادات التي غيّرتها الإضافة إلى قيمها السابقة؟'):
            done = SkinSettings(self.ctx).undo_all()
            self.d.notify('أُعيد %d إعداد' % len(done))
            self.c.refresh()


# ======================================================================== backup
class BackupView(View):
    title = 'النسخ الاحتياطي'
    hint = 'نسخة تلقائية قبل كل تعديل. الاستعادة نفسها تحفظ الحالة الحالية أولاً فيمكن التراجع عنها.'

    def rows(self):
        skin = self.ctx.skin
        out = []
        if skin.supports_menus:
            out += [action('نسخة احتياطية كاملة للقوائم الآن', self.backup_now, icon='g_save.png'),
                    action('حفظ التخطيط الحالي باسم…', self.save_layout, 'لحفظ ترتيب الرئيسية كاملاً واستعادته لاحقاً.',
                           icon='g_save.png')]
            lays = Layouts(self.ctx).list()
            if lays:
                out.append(header('تخطيطاتي المحفوظة'))
                for m in lays:
                    out.append(Row(m['name'], when(m['time']), '%d ملفات  •  %s %s' % (
                        len(m.get('files', [])), skin.name, m.get('skin_version', '')), 'g_layout.png', '',
                        click=(lambda x=m: self.layout_menu(x))))
            pre = skin.presets()
            if pre:
                out.append(header('تخطيطات جاهزة من السكن'))
                for title, folder in pre:
                    out.append(Row(title, 'جاهز', 'تخطيط يأتي مع %s. تُحفظ قوائمك الحالية قبل التطبيق.' % skin.name,
                                   'g_layout.png', GOLD, click=(lambda f=folder, t=title: self.apply_folder(f, t))))
        snaps = self.ctx.backups.list()
        out.append(header('النسخ الاحتياطية (%d)' % len(snaps)))
        for m in snaps:
            kind = {'manual': 'يدوية', 'pre-restore': 'قبل استعادة', 'auto': 'تلقائية'}.get(m.get('kind'), '')
            out.append(Row(m.get('reason') or m['id'], '%s  •  %s' % (when(m['time']), kind),
                           '\n'.join(os.path.basename(e['path']) + ('' if e['existed'] else ' (لم يكن موجوداً)')
                                     for e in m['files'][:8]), 'g_backup.png', '',
                           click=(lambda x=m: self.snapshot_menu(x))))
        return out

    def backup_now(self):
        paths = [r.user_path for r in self.ctx.skin.menus() if os.path.isfile(r.user_path)]
        if not paths:
            return self.d.ok('', 'لا توجد قوائم معدّلة بعد؛ السكن يستخدم قوائمه الافتراضية.')
        sid = self.ctx.backups.snapshot(paths, 'نسخة يدوية (%d ملفات)' % len(paths), kind='manual')
        self.ctx.changes.add('backup', 'نسخة يدوية', backup=sid)
        self.d.notify('أُنشئت النسخة الاحتياطية')
        self.c.refresh()

    def save_layout(self):
        name = self.d.input('اسم التخطيط', time.strftime('تخطيط %Y-%m-%d'))
        if name:
            Layouts(self.ctx).save(name)
            self.d.notify('حُفظ التخطيط «%s»' % name)
            self.c.refresh()

    def layout_menu(self, m):
        n = self.d.select(m['name'], ['تطبيق هذا التخطيط', 'حذف التخطيط'])
        if n == 0:
            self.apply_folder(m['folder'], m['name'])
        elif n == 1 and self.d.yesno('حذف', 'حذف التخطيط «%s»؟' % m['name']):
            Layouts(self.ctx).delete(m['folder'])
            self.c.refresh()

    def apply_folder(self, folder, title):
        if not self.d.yesno('تطبيق تخطيط', 'استبدال قوائم الرئيسية بالتخطيط «%s»؟[CR]تُحفظ قوائمك الحالية في نسخة '
                                           'احتياطية يمكن استعادتها.' % title):
            return
        try:
            Layouts(self.ctx).apply_folder(folder, title)
        except Exception as exc:
            return self.d.ok('تعذّر التطبيق', str(exc))
        self.c.ask_rebuild()
        self.c.refresh()

    def snapshot_menu(self, m):
        bad = self.ctx.backups.verify(m['id'])
        files = '[CR]'.join('• %s%s' % (e['path'], '' if e['existed'] else '  (لم يكن موجوداً — سيُنقل إن وُجد)')
                            for e in m['files'])
        n = self.d.select(m.get('reason') or m['id'], ['استعادة هذه النسخة', 'عرض التفاصيل'])
        if n == 1:
            self.d.text(m['id'], 'السبب: %s[CR]الوقت: %s[CR]السلامة: %s[CR][CR]%s' % (
                m.get('reason'), when(m['time']), 'سليمة' if not bad else 'تالفة: %s' % ', '.join(bad), files))
        elif n == 0:
            if bad:
                return self.d.ok('لا يمكن الاستعادة', 'النسخة تالفة: %s' % ', '.join(bad))
            if not self.d.yesno('استعادة', 'استعادة الملفات إلى حالتها في %s؟[CR][CR]%s' % (when(m['time']), files)):
                return
            safety = self.ctx.backups.restore(m['id'])
            self.ctx.changes.add('restore', 'استعادة %s' % m['id'], backup=safety)
            for r in self.ctx.skin.menus():
                if any(e['path'] == r.user_path for e in m['files']):
                    self.ctx.skin.after_menu_write(r)
            self.d.notify('تمت الاستعادة')
            self.c.ask_rebuild()
            self.c.refresh()


# ======================================================================== logs
class LogView(View):
    title = 'سجل الأخطاء'
    hint = 'سجل كل ما غيّرته الإضافة، وتحليل أخطاء كودي المرتبطة بالسكن والودجات.'

    def rows(self):
        out = [action('تحليل سجل كودي الآن', self.analyse, 'يقرأ آخر جزء من kodi.log ويجمع الأخطاء حسب النوع.',
                      icon='g_search.png')]
        summary = getattr(self.c, 'log_summary', None)
        if summary:
            out.append(header('أخطاء كودي في هذه الجلسة (%d)' % summary['total']))
            names = {'includes': 'أجزاء سكن ناقصة', 'dirs': 'مسارات فشل تحميلها', 'python': 'أخطاء إضافات',
                     'xml': 'أخطاء XML', 'other': 'أخطاء أخرى'}
            for key in ('includes', 'dirs', 'python', 'xml', 'other'):
                for name, n in sorted(summary[key].items(), key=lambda kv: -kv[1])[:8]:
                    out.append(info('%s: %s' % (names[key], name), '×%d' % n, name, WARN if key != 'other' else DIM))
        entries = self.ctx.changes.entries(150)
        out.append(header('تغييرات الإضافة (%d)' % len(entries)))
        for e in entries:
            out.append(Row(e.get('detail') or e.get('action'), when(e.get('time')),
                           'العملية: %s%s' % (e.get('action'), '\nنسخة احتياطية: %s' % e['backup'] if e.get('backup') else ''),
                           'g_check.png' if e.get('ok', True) else 'g_info.png', GOOD if e.get('ok', True) else BAD,
                           click=(lambda x=e: self.entry(x)) if e.get('backup') else None))
        return out

    def analyse(self):
        from resources.lib.diagnostics import logscan
        lines = logscan.tail(self.ctx.kodi.translate('special://logpath/kodi.log'))
        if lines is None:
            return self.d.ok('', 'تعذّر قراءة kodi.log')
        self.c.log_summary = logscan.scan(lines)
        self.c.refresh()

    def entry(self, e):
        m = self.ctx.backups.manifest(e['backup'])
        if not m:
            return self.d.ok('', 'النسخة الاحتياطية لهذا التغيير لم تعد موجودة.')
        BackupView(self.c).snapshot_menu(m)


# ======================================================================== settings
class SettingsView(View):
    title = 'الإعدادات'
    hint = ''

    def rows(self):
        skin = self.ctx.skin
        out = [action('إعدادات الإضافة', self.c.open_settings, 'مهلة اختبار الودجات، الفحص المجدول، عدد النسخ…',
                      icon='g_settings.png')]
        if skin.supports_menus:
            out.append(action('إعادة توليد الرئيسية', self.c.ask_rebuild, 'يبني القوائم والودجات من جديد.',
                              icon='g_refresh.png'))
        out.append(action('إعادة تحميل السكن', self.reload_skin, 'أخف من إعادة تشغيل كودي.', icon='g_refresh.png'))
        out.append(action('دليل الاستخدام', self.help, icon='g_info.png'))
        out.append(header('معلومات'))
        out.append(info('مجلد بيانات الإضافة', '', self.ctx.profile))
        if skin.supports_menus:
            out.append(info('مجلد قوائم السكن', '', skin.nodes_dir))
        return out

    def reload_skin(self):
        if self.d.yesno('إعادة تحميل السكن', 'ستُغلق النافذة ويُعاد تحميل السكن الآن. متابعة؟'):
            self.ctx.changes.add('reload_skin', self.ctx.skin.id)
            self.c.close()
            self.ctx.kodi.builtin('ReloadSkin()')

    def help(self):
        from resources.lib.core import safeio
        path = os.path.join(self.c.addon_path, 'README.md')
        try:
            text = safeio.read_text(path)
        except (IOError, OSError):
            text = 'README.md غير موجود'
        self.d.text('دليل الاستخدام', text.replace('**', '').replace('`', ''))


SECTIONS = (
    ('dashboard', 'لوحة التحكم', 'g_home.png', DashboardView),
    ('scan', 'فحص السكن', 'g_search.png', ScanView),
    ('repair', 'إصلاح المشاكل', 'g_wrench.png', RepairView),
    ('home', 'إدارة Home', 'g_menu.png', HomeView),
    ('widgets', 'إدارة Widgets', 'g_widget.png', WidgetsView),
    ('shortcuts', 'إدارة الاختصارات', 'g_link.png', ShortcutsView),
    ('customize', 'تخصيص الواجهة', 'g_magic.png', CustomizeView),
    ('backup', 'النسخ الاحتياطي', 'g_backup.png', BackupView),
    ('log', 'سجل الأخطاء', 'g_log.png', LogView),
    ('settings', 'الإعدادات', 'g_settings.png', SettingsView),
)


class Controller(object):
    """Navigation (one view stack per section) and the actions shared by several views."""

    def __init__(self, ctx, dialogs, host, addon_path=''):
        self.ctx = ctx
        self.d = dialogs
        self.host = host
        self.addon_path = addon_path
        self.section = 0
        self.stacks = {}
        self.log_summary = None

    # ---------- navigation ----------
    @property
    def view(self):
        key = SECTIONS[self.section][0]
        if key not in self.stacks:
            self.stacks[key] = [SECTIONS[self.section][3](self)]
        return self.stacks[key][-1]

    def open_section(self, i):
        if i == self.section:
            return
        if not self.view.leave():
            return
        self.section = i
        self.refresh()

    def goto(self, key):
        for i, s in enumerate(SECTIONS):
            if s[0] == key:
                self.section = i
                self.stacks.pop(key, None)
        self.refresh()

    def push(self, view):
        self.view                                   # make sure the section's stack exists
        self.stacks[SECTIONS[self.section][0]].append(view)
        self.refresh()

    def back(self):
        """True when the view stack moved; False means the caller may close/return to sections."""
        stack = self.stacks.get(SECTIONS[self.section][0]) or []
        if len(stack) <= 1:
            return False
        if stack[-1].leave():
            stack.pop()
            self.refresh()
        return True

    def can_close(self):
        stack = self.stacks.get(SECTIONS[self.section][0]) or []
        return all(v.leave() for v in reversed(stack))

    def rows(self):
        try:
            return self.view.rows()
        except Exception as exc:
            import traceback
            self.ctx.kodi.log_error('view %s failed: %s\n%s' % (self.view.title, exc, traceback.format_exc()))
            return [info('تعذّر عرض هذا القسم', '', str(exc), BAD)]

    def click(self, row):
        if row and row.click:
            try:
                row.click()
            except Exception as exc:
                import traceback
                self.ctx.kodi.log_error('action failed: %s\n%s' % (exc, traceback.format_exc()))
                self.d.ok('حدث خطأ', 'تعذّر تنفيذ العملية:[CR]%s' % exc)
            self.refresh()

    def refresh(self):
        self.host.refresh()

    def close(self):
        self.host.close()

    def open_settings(self):
        self.host.open_settings()

    # ---------- shared helpers ----------
    def ref_by_name(self, name):
        for r in self.ctx.skin.menus():
            if r.name == name:
                return r
        return None

    def find_loc(self, editor, widget):
        guid = widget.item.get('guid')
        for loc, it, _k, _d in walk(editor.items):
            if guid and it.get('guid') == guid:
                return loc
        try:
            it = get(editor.items, widget.loc)
            return widget.loc if it.get('path') == widget.item.get('path') else None
        except (IndexError, KeyError, TypeError):
            return None

    def editor_for_widget(self, w):
        if len(w.loc) == 1:
            return MenuEditView(self, w.ref)
        top = MenuEditView(self, w.ref)
        self.view
        self.stacks[SECTIONS[self.section][0]].append(top)
        return MenuEditView(self, w.ref, top.ed, tuple(w.loc[:-2]), w.loc[-2])

    def issue_row(self, it):
        cat = CATEGORY_LABEL.get(it.category, it.category)
        fix = RepairEngine(self.ctx).title(it)
        label2 = '%s%s' % (SEVERITY_LABEL.get(it.severity, ''), '  •  إصلاح: %s' % fix if fix else '')
        desc = 'السبب: %s\nالحل: %s\nالقسم: %s' % (it.cause, it.solution, cat)
        return Row(it.title, label2, desc, 'g_alert.png', SEVERITY_COLOR.get(it.severity, ''),
                   click=lambda: self.issue_dialog(it))

    def issue_dialog(self, it):
        fix = RepairEngine(self.ctx).title(it)
        text = '[B]%s[/B][CR][CR][B]الخطورة:[/B] %s[CR][B]السبب المحتمل:[/B] %s[CR][B]طريقة الإصلاح:[/B] %s[CR]' \
               '[B]الإصلاح التلقائي:[/B] %s' % (
                   it.title, SEVERITY_LABEL.get(it.severity), it.cause, it.solution,
                   ('%s (%s)' % (fix, 'آمن' if it.auto_safe else 'يحتاج موافقتك')) if fix else 'غير متاح — يدوي')
        if it.detail:
            text += '[CR][B]تفاصيل:[/B] %s' % it.detail
        if not fix:
            return self.d.text('تفاصيل المشكلة', text)
        n = self.d.select(it.title, ['تنفيذ الإصلاح: %s' % fix, 'عرض التفاصيل'])
        if n == 1:
            self.d.text('تفاصيل المشكلة', text)
        elif n == 0:
            if it.fix in ('hide_widget', 'hide_item', 'reset_menu', 'restore_menu', 'rebuild_home'):
                if not self.d.yesno(fix, '%s[CR][CR]سيُعاد توليد الرئيسية ويُعاد تحميل السكن بعد الإصلاح.' % it.title):
                    return
            ok, msg = RepairEngine(self.ctx).apply(it)
            self.d.notify(msg, error=not ok)
            if ok:
                self.rescan_quiet()

    def auto_fix(self):
        rep = DiagnosticEngine(self.ctx).last()
        safe = [i for i in (rep['issues'] if rep else []) if i.auto_safe]
        if not safe:
            return self.d.ok('', 'لا توجد مشاكل يمكن إصلاحها تلقائياً بأمان.')
        text = '[CR]'.join('• %s — %s' % (i.title, RepairEngine(self.ctx).title(i)) for i in safe)
        if not self.d.yesno('إصلاح تلقائي', 'سيتم:[CR]%s[CR][CR]قد يُعاد تحميل السكن في النهاية. متابعة؟' % text):
            return
        results = RepairEngine(self.ctx).apply_many(safe)
        failed = [m for _i, ok, m in results if not ok]
        self.d.notify('اكتمل الإصلاح (%d)%s' % (len(results) - len(failed), '، فشل %d' % len(failed) if failed else ''),
                      error=bool(failed))
        if failed:
            self.d.text('إصلاحات لم تنجح', '[CR]'.join(failed))
        self.rescan_quiet()

    def rescan_quiet(self):
        DiagnosticEngine(self.ctx).run(only=QUICK_CHECKS)

    def run_scan(self, quick=True, only=None, goto=None):
        if self.ctx.kodi.is_playing_video() and not self.d.yesno(
                'فحص أثناء التشغيل', 'يُشغَّل فيديو الآن. الفحص خفيف لكنه يقرأ ملفات السكن. متابعة؟'):
            return

        def work(progress):
            return DiagnosticEngine(self.ctx).run(only=only or (QUICK_CHECKS if quick else None), progress=progress)

        def done(issues):
            self.d.notify('اكتمل الفحص: %d مشكلة' % len(issues) if issues else 'اكتمل الفحص: لا مشاكل')
            if goto:
                self.goto(goto)
            elif SECTIONS[self.section][0] not in ('scan', 'repair'):
                self.goto('scan')
            else:
                self.refresh()
        self.host.run_async('جارٍ الفحص…', work, done)

    def test_all_widgets(self):
        self.test_widgets(collect(self.ctx.skin))

    def test_widgets(self, widgets, show=False):
        ins = Inspector(self.ctx)

        def work(progress):
            def p(n, total, w):
                return progress(n, total, self.ctx.kodi.localize(w.item.get('label', '')))
            return ins.test_all(widgets, p)

        def done(results):
            if show and len(widgets) == 1:
                r = results.get(widgets[0].path) or ins.last(widgets[0])
                msg = '%s%s' % (STATUS_LABEL.get(r['status'], r['status']),
                                ' — %d عنصر' % r['count'] if r.get('count') is not None else '')
                if r.get('error'):
                    msg += '[CR]%s' % r['error']
                if r['status'] == 'empty':
                    msg += '[CR]المصدر يعمل لكنه لا يحتوي عناصر الآن (ليس عطلاً بالضرورة).'
                self.d.ok(self.ctx.kodi.localize(widgets[0].item.get('label', '')), msg)
            else:
                bad = len([r for r in results.values() if r['status'] in BROKEN])
                self.d.notify('اختُبر %d ودجت، %d معطل' % (len(results), bad), error=bool(bad))
            self.refresh()
        self.host.run_async('جارٍ اختبار الودجات…', work, done)

    def test_widget_item(self, ref, loc, item):
        from resources.lib.widgets.inspector import Widget
        self.test_widgets([Widget(ref, loc, item, None)], show=True)

    def pick_path(self, widget, current=''):
        """Let the user choose a target. Returns (label, path, target) or None."""
        ins = Inspector(self.ctx)

        def available(aid):
            return ins.addon_state(aid) == 'enabled'
        modes = ['من القائمة الجاهزة', 'تصفح المكتبة والإضافات', 'كتابة المسار يدوياً']
        n = self.d.select('المسار الحالي: %s' % (current or '—'), modes)
        if n == 0:
            choices = P.widget_sources(self.ctx.kodi, self.ctx.skin, available) if widget else P.shortcut_targets(available)
            k = self.d.select('اختر', [(c[0], c[1]) for c in choices])
            return choices[k] if k >= 0 else None
        if n == 1:
            p = self.d.browse_folder('اختر المجلد أو الإضافة')
            if not p:
                return None
            label = p.rstrip('/').split('/')[-1] or p
            return (label, p, 'videos') if widget else (label, 'ActivateWindow(Videos,"%s",return)' % p, '')
        if n == 2:
            p = self.d.input('المسار', current)
            if not p:
                return None
            plain_dir = '://' in p and not p.startswith(('ActivateWindow', 'RunScript'))
            target = 'videos' if (widget or plain_dir) else ''
            return (p, p, target)
        return None

    def commit(self, editor):
        """Preview → confirm → backup + save → offer to rebuild. True when saved."""
        if not editor.dirty:
            return True
        if not self.d.yesno('تأكيد التغييرات', editor.preview() + '[CR][CR]تطبيق هذه التغييرات؟',
                            yes='تطبيق', no='إلغاء'):
            return False
        try:
            editor.save()
        except Exception as exc:
            self.d.ok('لم تُحفظ التغييرات', 'لم يُكتب أي شيء:[CR]%s' % exc)
            return False
        self.d.notify('حُفظت التغييرات (مع نسخة احتياطية)')
        self.ask_rebuild()
        return True

    def ask_rebuild(self):
        skin = self.ctx.skin
        if not skin.supports_menus:
            return
        if not skin.can_rebuild():
            return self.d.ok('', 'Skin Variables غير مفعّلة؛ لا يمكن تطبيق القوائم على الرئيسية.')
        if self.d.yesno('تطبيق على الرئيسية', 'إعادة توليد الرئيسية الآن لتظهر التغييرات؟[CR]'
                        'سيُعاد تحميل السكن خلال ثوانٍ وتُغلق هذه النافذة.', yes='الآن', no='لاحقاً'):
            self.ctx.changes.add('rebuild_home', 'بطلب المستخدم')
            self.close()
            skin.rebuild_home()
