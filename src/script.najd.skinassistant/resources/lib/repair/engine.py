# -*- coding: utf-8 -*-
"""Repairs. Every repair: (1) snapshots the files it touches, (2) acts, (3) is written to the change log.
Repairs never modify the skin's own files; menu repairs only touch the user's skinvariables copies."""
from resources.lib.core import safeio
from resources.lib.menus.model import MenuEditor, get, park_menu_file, write_menu_file


class RepairError(Exception):
    pass


def _ref(ctx, name):
    for r in ctx.skin.menus():
        if r.name == name:
            return r
    raise RepairError('القائمة غير موجودة: %s' % name)


def _find_loc(editor, loc, guid):
    """Locate an item by guid first (menus may have changed since the scan), else by position."""
    from resources.lib.menus.model import walk
    if guid:
        for l, it, _k, _d in walk(editor.items):
            if it.get('guid') == guid:
                return l
    try:
        get(editor.items, tuple(loc))
        return tuple(loc)
    except (IndexError, KeyError, TypeError):
        raise RepairError('العنصر لم يعد موجوداً')


# ---------------------------------------------------------------- the repairs
def fix_rebuild_home(ctx):
    if not ctx.skin.rebuild_home():
        raise RepairError('تعذّر إعادة التوليد: إضافة Skin Variables غير مثبتة أو معطلة')
    ctx.changes.add('rebuild_home', 'إعادة توليد الرئيسية (%s)' % ctx.skin.id)
    return 'جارٍ إعادة توليد الرئيسية؛ سيُعاد تحميل السكن تلقائياً.'


def fix_rebuild_views(ctx):
    ctx.kodi.builtin('RunScript(script.skinvariables,action=buildviews)')
    ctx.changes.add('rebuild_views', 'توليد ملف طرق العرض (%s)' % ctx.skin.id)
    return 'جارٍ توليد ملف طرق العرض.'


def fix_enable_addon(ctx, addon_id):
    ctx.kodi.set_addon_enabled(addon_id, True)
    a = ctx.kodi.addon(addon_id)
    if not a or not a.get('enabled'):
        raise RepairError('لم يقبل كودي تفعيل %s' % addon_id)
    ctx.changes.add('enable_addon', addon_id)
    return 'تم تفعيل %s' % (a.get('name') or addon_id)


def fix_install_addon(ctx, addon_id):
    ctx.kodi.builtin('InstallAddon(%s)' % addon_id)
    ctx.changes.add('install_addon', 'طلب تثبيت %s' % addon_id)
    return 'طُلب تثبيت %s؛ وافق على نافذة كودي لإتمامه.' % addon_id


def fix_update_addons(ctx):
    ctx.kodi.builtin('UpdateAddonRepos')
    ctx.kodi.builtin('UpdateLocalAddons')
    ctx.changes.add('update_addons', 'تحديث المستودعات والإضافات')
    return 'جارٍ البحث عن تحديثات الإضافات.'


def fix_reset_menu(ctx, menu):
    ref = _ref(ctx, menu)
    sid = park_menu_file(ctx, ref, 'إرجاع «%s» لافتراضي السكن' % ref.title)
    ctx.skin.rebuild_home()
    return 'أُرجعت «%s» لافتراضي السكن (النسخة السابقة محفوظة: %s).' % (ref.title, sid or '—')


def fix_restore_menu(ctx, menu):
    ref = _ref(ctx, menu)
    blob = ctx.backups.latest_for(ref.user_path, good=lambda p: isinstance(safeio.read_json(p)[0], list))
    if not blob:
        return fix_reset_menu(ctx, menu)
    data, _err = safeio.read_json(blob)
    write_menu_file(ctx, ref, data, 'استعادة آخر نسخة سليمة من «%s»' % ref.title)
    ctx.skin.rebuild_home()
    return 'استُعيدت آخر نسخة سليمة من «%s».' % ref.title


def _hide(ctx, menu, loc, guid, what):
    if not ctx.skin.supports_disabled():
        raise RepairError('هذا السكن لا يدعم إخفاء العناصر')
    ed = MenuEditor(ctx, _ref(ctx, menu))
    l = _find_loc(ed, loc, guid)
    ed.set_disabled(l, True)
    ed.save('إخفاء %s' % what)
    ctx.skin.rebuild_home()
    return 'تم الإخفاء: %s' % ed.label(get(ed.items, l))


def fix_hide_widget(ctx, menu, loc, guid=''):
    return _hide(ctx, menu, loc, guid, 'ودجت')


def fix_hide_item(ctx, menu, loc, guid=''):
    return _hide(ctx, menu, loc, guid, 'عنصر')


def fix_disable_debug_log(ctx):
    ctx.kodi.set_setting('debug.showloginfo', False)
    ctx.changes.add('kodi_setting', 'debug.showloginfo = false')
    return 'أُوقف سجل التصحيح.'


def fix_skin_setting(ctx, name, value):
    from resources.lib.ux.presets import SkinSettings
    SkinSettings(ctx).apply([(name, bool(value))], 'إعداد من الإصلاح: %s' % name)
    return 'طُبّق الإعداد %s' % name


# ---------------------------------------------------------------- stronger steps (home doctor)
def fix_clear_menu_cache(ctx):
    """Old menu copies kept in memory by skinvariables can write old menus back or show them."""
    if not ctx.skin.supports_menus:
        raise RepairError('هذا السكن لا يستخدم قوائم Skin Variables')
    ctx.skin.clear_menu_cache()
    ctx.changes.add('clear_menu_cache', 'مسح نسخ القوائم المؤقتة (%s)' % ctx.skin.id)
    ctx.skin.rebuild_home()
    return 'مُسحت النسخ المؤقتة وجارٍ إعادة بناء الرئيسية.'


def fix_reset_all_menus(ctx):
    """Every user menu back to the skin's defaults, in one restorable backup."""
    import os
    refs = [r for r in ctx.skin.menus() if os.path.isfile(r.user_path)]
    if not refs:
        raise RepairError('القوائم على افتراضي السكن أصلاً')
    from resources.lib.ux.layouts import Layouts
    Layouts(ctx).save('قبل إرجاع كل القوائم للافتراضي')
    sid = ctx.backups.snapshot([r.user_path for r in refs], 'قبل إرجاع كل القوائم للافتراضي', kind='manual')
    for r in refs:
        os.remove(r.user_path)          # verified copies are in the snapshot
    ctx.skin.clear_menu_cache()
    ctx.changes.add('menu_reset', 'إرجاع %d قائمة لافتراضي السكن' % len(refs), backup=sid)
    ctx.skin.rebuild_home()
    return 'أُرجعت %d قائمة لافتراضي السكن (محفوظة في النسخ الاحتياطي وفي «تخطيطاتي»).' % len(refs)


def fix_reset_skin_settings(ctx):
    """Kodi's own Skin.ResetSettings, after saving the whole look so it can be put back."""
    from resources.lib.ux.skinoptions import Looks
    Looks(ctx).save('قبل إعادة ضبط إعدادات السكن')
    ctx.kodi.builtin('Skin.ResetSettings')
    ctx.changes.add('skin_reset', 'إعادة ضبط إعدادات السكن (%s)' % ctx.skin.id)
    ctx.skin.rebuild_home()
    return 'أُعيد ضبط إعدادات السكن. مظهرك السابق محفوظ باسم «قبل إعادة ضبط إعدادات السكن».'


def fix_reload_skin(ctx):
    ctx.changes.add('reload_skin', ctx.skin.id)
    ctx.kodi.builtin('ReloadSkin()')
    return 'جارٍ إعادة تحميل السكن.'


FIXERS = {
    'clear_menu_cache': ('مسح نسخ القوائم المؤقتة', fix_clear_menu_cache),
    'reset_all_menus': ('إرجاع كل القوائم للافتراضي', fix_reset_all_menus),
    'reset_skin_settings': ('إعادة ضبط إعدادات السكن', fix_reset_skin_settings),
    'reload_skin': ('إعادة تحميل السكن', fix_reload_skin),
    'rebuild_home': ('إعادة توليد الرئيسية', fix_rebuild_home),
    'rebuild_views': ('توليد طرق العرض', fix_rebuild_views),
    'enable_addon': ('تفعيل الإضافة', fix_enable_addon),
    'install_addon': ('تثبيت الإضافة', fix_install_addon),
    'update_addons': ('تحديث الإضافات', fix_update_addons),
    'reset_menu': ('إرجاع القائمة للافتراضي', fix_reset_menu),
    'restore_menu': ('استعادة نسخة سليمة', fix_restore_menu),
    'hide_widget': ('إخفاء الودجت', fix_hide_widget),
    'hide_item': ('إخفاء العنصر', fix_hide_item),
    'disable_debug_log': ('إيقاف سجل التصحيح', fix_disable_debug_log),
    'skin_setting': ('تطبيق الإعداد', fix_skin_setting),
}
# repairs that rebuild on their own; when several run together the rebuild happens once at the end
REBUILDS = ('reset_menu', 'restore_menu', 'hide_widget', 'hide_item')


class RepairEngine(object):
    def __init__(self, ctx):
        self.ctx = ctx

    def title(self, issue):
        return FIXERS[issue.fix][0] if issue.fix in FIXERS else ''

    def apply(self, issue):
        """(ok, message)"""
        if issue.fix not in FIXERS:
            return False, 'لا يوجد إصلاح تلقائي لهذه المشكلة'
        try:
            msg = FIXERS[issue.fix][1](self.ctx, **issue.fix_args)
            return True, msg
        except Exception as exc:
            self.ctx.kodi.log_error('repair %s failed: %s' % (issue.fix, exc))
            self.ctx.changes.add(issue.fix, 'فشل: %s' % exc, ok=False)
            return False, str(exc)

    def apply_many(self, issues):
        """Apply several repairs, rebuilding the home screen only once. Returns [(issue, ok, msg)]."""
        out, need_rebuild = [], False
        skin = self.ctx.skin
        original = skin.rebuild_home
        skin.rebuild_home = lambda: True          # defer rebuilds of individual menu repairs
        try:
            for it in issues:
                if it.fix == 'rebuild_home' or it.fix in REBUILDS:
                    need_rebuild = True
                    if it.fix == 'rebuild_home':
                        out.append((it, True, 'ستُعاد التوليد في النهاية'))
                        continue
                ok, msg = self.apply(it)
                out.append((it, ok, msg))
        finally:
            skin.rebuild_home = original
        if need_rebuild:
            try:
                fix_rebuild_home(self.ctx)
            except RepairError as exc:
                out.append((None, False, str(exc)))
        return out
