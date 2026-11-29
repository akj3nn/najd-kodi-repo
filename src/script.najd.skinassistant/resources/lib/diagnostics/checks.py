# -*- coding: utf-8 -*-
"""Individual diagnostic checks. Each takes a Scan and returns a list of Issues.
Checks only read; repairs live in repair.engine."""
import os
import re

from resources.lib.core import safeio
from resources.lib.core.issues import CRITICAL, HIGH, INFO, LOW, MEDIUM, Issue
from resources.lib.diagnostics import logscan
from resources.lib.menus.model import is_disabled, walk
from resources.lib.skins.base import version_lower
from resources.lib.widgets.inspector import plugin_id

CAT_HOME, CAT_WIDGETS, CAT_MENUS, CAT_XML, CAT_ADDONS, CAT_SETTINGS, CAT_PERF, CAT_LOG = (
    'home', 'widgets', 'menus', 'xml', 'addons', 'settings', 'performance', 'log')
CATEGORY_LABEL = {CAT_HOME: 'الشاشة الرئيسية', CAT_WIDGETS: 'الودجات', CAT_MENUS: 'القوائم والاختصارات',
                  CAT_XML: 'ملفات XML', CAT_ADDONS: 'الإضافات والتعارضات', CAT_SETTINGS: 'الإعدادات',
                  CAT_PERF: 'الأداء', CAT_LOG: 'سجل كودي'}


def _names(items, n=5):
    items = list(items)
    more = ' و%d غيرها' % (len(items) - n) if len(items) > n else ''
    return '، '.join(items[:n]) + more


# ---------------------------------------------------------------- skin support
def check_support(scan):
    skin = scan.skin
    if skin.supports_menus:
        return []
    return [Issue('skin_unsupported', CAT_HOME, INFO, 'السكن الحالي (%s) غير مدعوم بالكامل' % skin.name,
                  'إدارة القوائم والودجات مصممة لسكنات Arctic Fuse وما يشبهها (Skin Variables).',
                  'فحص XML والإضافات والسجل يعمل مع أي سكن. لإدارة الرئيسية استخدم Arctic Fuse.')]


# ---------------------------------------------------------------- dependencies
def check_dependencies(scan):
    skin, kodi, out = scan.skin, scan.kodi, []
    for aid, need, optional in skin.requirements():
        a = kodi.addon(aid)
        crit = aid in skin.critical_addons()
        if not a:
            if optional:
                continue
            out.append(Issue('dep_missing', CAT_ADDONS, CRITICAL if crit else HIGH,
                             'إضافة يحتاجها السكن غير مثبتة: %s' % aid,
                             'السكن يعتمد على هذه الإضافة%s.' % (' لبناء القوائم والودجات' if crit else ''),
                             'ثبّتها من المستودع الرسمي لكودي.', fix='install_addon', fix_args={'addon_id': aid}))
            continue
        if not a.get('enabled'):
            out.append(Issue('dep_disabled', CAT_ADDONS, CRITICAL if crit else HIGH,
                             'إضافة يحتاجها السكن معطلة: %s' % (a.get('name') or aid),
                             'الإضافة مثبتة لكنها معطلة، فتتوقف أجزاء من السكن%s.' %
                             (' (القوائم والرئيسية)' if crit else ''),
                             'تفعيل الإضافة.', fix='enable_addon', fix_args={'addon_id': aid}, auto_safe=True))
        if need and version_lower(a.get('version', ''), need):
            out.append(Issue('dep_old', CAT_ADDONS, HIGH,
                             'إصدار %s أقدم من المطلوب' % (a.get('name') or aid),
                             'المثبت %s والسكن يطلب %s على الأقل؛ قد تظهر أخطاء أو ودجات فارغة.' % (a.get('version'), need),
                             'تحديث الإضافات من المستودعات.', fix='update_addons'))
        if a.get('broken'):
            out.append(Issue('dep_broken', CAT_ADDONS, HIGH, 'الإضافة %s معلَّمة كمعطوبة' % (a.get('name') or aid),
                             'المستودع وسمها بأنها لا تعمل: %s' % a.get('broken'),
                             'ابحث عن بديل أو انتظر تحديثاً من مطوّرها.'))
    return out


# ---------------------------------------------------------------- generated home includes
def check_generated(scan):
    skin, out = scan.skin, []
    if not skin.supports_menus:
        return out
    for filename, folder, source in skin.generated_files():
        path = os.path.join(skin.path, folder, filename)
        main = source == 'skinvariables-generator.json'
        sev = CRITICAL if main else MEDIUM
        what = 'ملف الرئيسية المولَّد' if main else 'ملف مولَّد (%s)' % filename
        if not os.path.isfile(path):
            out.append(Issue('gen_missing', CAT_HOME, sev, '%s غير موجود' % what,
                             'السكن يبني القوائم والودجات في هذا الملف عند أول تشغيل أو بعد التعديل. '
                             'غيابه يجعل الرئيسية فارغة (يحدث بعد تحديث السكن أو تعطّل skinvariables).',
                             'إعادة توليد الرئيسية.', fix='rebuild_home', auto_safe=True, detail=filename))
            continue
        err = safeio.check_xml(path)
        if err:
            out.append(Issue('gen_broken', CAT_HOME, sev, '%s تالف' % what, 'تعذّر قراءة XML: %s' % err,
                             'إعادة توليد الرئيسية.', fix='rebuild_home', auto_safe=True, detail=filename))
            continue
        try:
            refs = re.findall(r'<include[^>]*\sfile="([^"]+)"', safeio.read_text(path))
        except (IOError, OSError):
            refs = []
        lost = [r for r in refs if not os.path.isfile(os.path.join(skin.path, folder, r))]
        if lost:
            out.append(Issue('gen_partial', CAT_HOME, sev, '%s يشير إلى ملفات غير موجودة' % what,
                             'الملفات: %s' % _names(lost), 'إعادة توليد الرئيسية.',
                             fix='rebuild_home', auto_safe=True, detail=filename))
            continue
        if not main:
            continue
        # the dispatcher may only point at per-profile files: look at what it really includes
        files = [path] + [os.path.join(skin.path, folder, r) for r in refs]
        try:
            text = '\n'.join(safeio.read_text(f) for f in files)
        except (IOError, OSError, UnicodeDecodeError):
            text = ''
        if text and '<include name=' not in text and '<variable name=' not in text:
            out.append(Issue('gen_empty', CAT_HOME, CRITICAL, 'ملف الرئيسية المولَّد فارغ',
                             'الملف موجود لكن لا يحتوي أي قسم أو ودجت، فتظهر الرئيسية فارغة '
                             '(توليد انقطع في منتصفه أو قوائم فارغة).',
                             'إعادة توليد الرئيسية.', fix='rebuild_home', auto_safe=True, detail=filename))
            continue
        built = max(os.path.getmtime(f) for f in files if os.path.isfile(f))
        newer = [r.title for r in skin.menus() if os.path.isfile(r.user_path) and os.path.getmtime(r.user_path) > built + 2]
        if newer:
            out.append(Issue('gen_stale', CAT_HOME, HIGH, 'تعديلات القوائم لم تُطبَّق على الرئيسية',
                             'هذه القوائم تغيّرت بعد آخر توليد للرئيسية، فالرئيسية تعرض نسخة قديمة: %s. '
                             'يحدث عند تعديل القوائم بأداة أخرى أو انقطاع إعادة البناء.' % _names(newer),
                             'إعادة توليد الرئيسية.', fix='rebuild_home', auto_safe=True, detail=filename))
    return out


# ---------------------------------------------------------------- skin xml
def check_skin_xml(scan):
    skin, out = scan.skin, []
    generated = set(f for f, _d, _s in skin.generated_files())
    present = {}
    for f in skin.xml_files():
        present.setdefault(os.path.dirname(f), set()).add(os.path.basename(f))
        if os.path.basename(f) in generated or '-kodiprofile-' in f:
            continue
        err = safeio.check_xml(f)
        if err:
            name = os.path.basename(f)
            key = name.lower().startswith(('home', 'includes', 'startup'))
            out.append(Issue('xml_broken', CAT_XML, CRITICAL if key else HIGH, 'ملف السكن %s تالف' % name, err,
                             'لا تعدّل ملفات السكن يدوياً؛ أعد تثبيت السكن من مستودعه لاستعادة الملف الأصلي.',
                             detail=name))
    # files included by the skin that do not exist
    missing = set()
    for folder, names in present.items():
        for f in names:
            if f in generated:
                continue
            try:
                text = safeio.read_text(os.path.join(folder, f))
            except (IOError, OSError, UnicodeDecodeError):
                continue
            for ref in re.findall(r'<include[^>]*\sfile="([^"]+)"', text):
                if ref not in names and ref not in generated and '$' not in ref:
                    missing.add(ref)
    for ref in sorted(missing):
        if ref.startswith('script-skinvariables-skinusers'):
            if not getattr(skin, 'skin_user', ''):
                continue           # only included when a skin user profile is active
            out.append(Issue('gen_missing', CAT_HOME, CRITICAL, 'ملف مستخدمي السكن غير موجود',
                             'مستخدم السكن مفعّل لكن ملف قوائمه لم يُولَّد بعد.', 'إعادة توليد الرئيسية.',
                             fix='rebuild_home', auto_safe=True, detail=ref))
            continue
        if ref.startswith('script-skinviewtypes'):
            out.append(Issue('views_missing', CAT_XML, MEDIUM, 'ملف طرق العرض (Views) لم يُولَّد',
                             'Skin Variables تبني هذا الملف عند أول تشغيل؛ بدونه قد لا تعمل بعض طرق العرض.',
                             'توليد ملف طرق العرض.', fix='rebuild_views', auto_safe=True, detail=ref))
            continue
        out.append(Issue('xml_include_missing', CAT_XML, HIGH, 'ملف يضمّنه السكن غير موجود: %s' % ref,
                         'السكن يطلب هذا الملف لكنه ليس في مجلد السكن (تثبيت ناقص أو حذف).',
                         'أعد تثبيت السكن.', detail=ref))
    return out


# ---------------------------------------------------------------- menus
def _addon_issue(scan, pid, where):
    state = scan.inspector.addon_state(pid)
    if state == 'missing':
        return 'missing'
    if state == 'disabled':
        return 'disabled'
    return None


def check_menus(scan):
    skin, out = scan.skin, []
    if not skin.supports_menus:
        return out
    addon_hits = {}
    for ref, menu in scan.menus():
        if menu.user_error:
            restore = scan.ctx.backups.latest_for(ref.user_path, good=lambda p: safeio.read_json(p)[0] is not None)
            out.append(Issue('menu_corrupt', CAT_MENUS if not ref.main else CAT_HOME, CRITICAL if ref.main else HIGH,
                             'ملف القائمة «%s» تالف' % ref.title, 'تعذّر قراءة JSON: %s' % menu.user_error,
                             'استعادة آخر نسخة سليمة.' if restore else 'إرجاع القائمة لافتراضي السكن (يُحفظ الملف التالف في نسخة احتياطية).',
                             fix='restore_menu' if restore else 'reset_menu', fix_args={'menu': ref.name}, auto_safe=True))
            continue
        if ref.main and not menu.enabled_items:
            out.append(Issue('menu_main_empty', CAT_HOME, CRITICAL, 'القائمة الرئيسية فارغة',
                             'لا يوجد أي عنصر ظاهر في «%s»، فتظهر الرئيسية بلا أقسام.' % ref.title,
                             'إرجاعها لافتراضي السكن.' if menu.source == 'user' else 'أعد تثبيت السكن.',
                             fix='reset_menu' if menu.source == 'user' else None, fix_args={'menu': ref.name}))
        if ref.kind == 'widgets':
            continue
        for loc, it, kind, _d in walk(menu.items):
            if kind == 'widgets' or is_disabled(it):
                continue
            label = scan.kodi.localize(it.get('label', '')) or '(بدون اسم)'
            path = it.get('path', '') or ''
            pid = plugin_id(path[path.find('plugin://'):]) if 'plugin://' in path else None
            if pid:
                state = _addon_issue(scan, pid, label)
                if state:
                    addon_hits.setdefault((pid, state), []).append('%s ← %s' % (ref.title, label))
            hub_style = ref.main and skin.family == 'arctic_fuse_3'
            if not path and not it.get('submenu') and not hub_style:
                out.append(Issue('menu_item_nopath', CAT_MENUS, MEDIUM, 'عنصر بلا وظيفة: «%s»' % label,
                                 'العنصر في «%s» ليس له مسار ولا قائمة فرعية، فلا يحدث شيء عند الضغط.' % ref.title,
                                 'إخفاء العنصر (يمكن إظهاره لاحقاً من إدارة Home).' if skin.supports_disabled()
                                 else 'تعديل مساره أو حذفه من إدارة الاختصارات.',
                                 fix='hide_item' if skin.supports_disabled() else None,
                                 fix_args={'menu': ref.name, 'loc': list(loc), 'guid': it.get('guid', '')}))
    for (pid, state), where in addon_hits.items():
        out.append(_addon_issue_obj(pid, state, where, CAT_MENUS, 'اختصارات'))
    out.extend(check_empty_hubs(scan))
    out.extend(check_orphan_tabs(scan))
    return out


def check_orphan_tabs(scan):
    """Arctic Fuse 1/2: a tab (homemenu) shows only under the section (sidemenu) its sidemenu_guid names."""
    skin, out = scan.skin, []
    tabs_name = getattr(skin, 'TABS_MENU', None)
    if not tabs_name:
        return out
    loaded = dict((ref.name, menu) for ref, menu in scan.menus())
    main, tabs = loaded.get(skin.MAIN_MENU), loaded.get(tabs_name)
    if not main or not tabs:
        return out
    guids = set(it.get('guid') for it in main.items if isinstance(it, dict))
    lost = [scan.kodi.localize(it.get('label', '')) or '(بدون اسم)' for it in tabs.items
            if isinstance(it, dict) and it.get('sidemenu_guid') and it['sidemenu_guid'] not in guids]
    if lost:
        out.append(Issue('tabs_orphan', CAT_MENUS, LOW, 'تبويبات لا تظهر (%d)' % len(lost),
                         'هذه التبويبات مرتبطة بقسم لم يعد موجوداً في الشريط الجانبي: %s' % _names(lost),
                         'اربطها بقسم من «إدارة Home» أو احذفها.'))
    return out


def _addon_issue_obj(pid, state, where, cat, what):
    if state == 'missing':
        return Issue('addon_missing', cat, HIGH, '%s تعتمد على إضافة غير مثبتة: %s' % (what, pid),
                     'العناصر: %s' % _names(where), 'تثبيت الإضافة، أو تغيير مسار هذه العناصر.',
                     fix='install_addon', fix_args={'addon_id': pid})
    return Issue('addon_disabled', cat, HIGH, '%s تعتمد على إضافة معطلة: %s' % (what, pid),
                 'العناصر: %s' % _names(where), 'تفعيل الإضافة.', fix='enable_addon',
                 fix_args={'addon_id': pid}, auto_safe=True)


def check_empty_hubs(scan):
    """Arctic Fuse 3: an enabled hub with neither submenu items nor widgets opens an empty page."""
    skin, out = scan.skin, []
    if skin.family != 'arctic_fuse_3':
        return out
    loaded = dict((ref.name, menu) for ref, menu in scan.menus())
    hubs = loaded.get('hubs')
    if not hubs:
        return out
    for i, h in enumerate(hubs.items):
        if not isinstance(h, dict) or is_disabled(h) or not h.get('window'):
            continue
        w = str(h['window'])
        sub, wid = loaded.get(w + 'submenu'), loaded.get(w + 'widgets')
        customised = any(m is not None and m.source == 'user' for m in (sub, wid))
        # a hub that ships empty is the skin's own design (e.g. PVR); only flag hubs the user emptied
        if customised and (not sub or not sub.enabled_items) and (not wid or not wid.enabled_items):
            label = scan.kodi.localize(h.get('label', '')) or w
            out.append(Issue('hub_empty', CAT_HOME, MEDIUM, 'القسم «%s» فارغ' % label,
                             'القسم ظاهر في الرئيسية لكن ليس فيه قائمة فرعية ولا ودجات.',
                             'إخفاء القسم، أو أضف له ودجات من «إدارة الودجات».', fix='hide_item',
                             fix_args={'menu': 'hubs', 'loc': [i], 'guid': h.get('guid', '')}))
    return out


# ---------------------------------------------------------------- widgets
def check_widgets(scan):
    out, skin = [], scan.skin
    if not skin.supports_menus:
        return out
    addon_hits, per_container, seen = {}, {}, {}
    hide = skin.supports_disabled()
    for w in scan.widgets():
        if w.disabled:
            continue
        label = scan.kodi.localize(w.item.get('label', '')) or '(بدون اسم)'
        where = '%s ← %s' % (w.ref.title, label)
        args = {'menu': w.ref.name, 'loc': list(w.loc), 'guid': w.item.get('guid', '')}
        status, msg = scan.inspector.static_check(w)
        if status in ('addon_missing', 'addon_disabled'):
            addon_hits.setdefault((plugin_id(w.path), status.split('_')[1]), []).append(where)
        elif status == 'no_path':
            out.append(Issue('widget_nopath', CAT_WIDGETS, MEDIUM, 'ودجت بلا مسار: %s' % where,
                             'لا يوجد مصدر محتوى لهذا الودجت فيظهر صفاً فارغاً.',
                             'إخفاء الودجت أو اختيار مصدر له من إدارة الودجات.',
                             fix='hide_widget' if hide else None, fix_args=args))
        elif status == 'file_missing':
            out.append(Issue('widget_file_missing', CAT_WIDGETS, HIGH, 'ملف الودجت غير موجود: %s' % where, msg,
                             'إخفاء الودجت أو تغيير مساره.', fix='hide_widget' if hide else None, fix_args=args))
        elif status == 'error':
            out.append(Issue('widget_bad_file', CAT_WIDGETS, MEDIUM, 'مصدر الودجت تالف: %s' % where, msg,
                             'اختر مساراً آخر للودجت.'))
        else:
            last = scan.inspector.results.get(w.path) or {}
            if last.get('status') == 'error':
                out.append(Issue('widget_failed', CAT_WIDGETS, MEDIUM, 'آخر اختبار للودجت فشل: %s' % where,
                                 last.get('error') or 'المصدر أعاد خطأ.',
                                 'أعد الاختبار؛ إن تكرر فغيّر المسار أو تحقق من الإضافة المصدر.'))
            elif last.get('status') == 'timeout':
                out.append(Issue('widget_slow', CAT_PERF, LOW, 'ودجت بطيء: %s' % where,
                                 'لم يستجب خلال %s ثانية في آخر اختبار؛ يبطئ فتح الرئيسية.' % int(last.get('took') or 0),
                                 'قلّل عدد عناصره أو أخفه إن لم تستخدمه.'))
        key = (w.ref.name, tuple(w.loc[:-1]))
        per_container[key] = per_container.get(key, 0) + 1
        if w.path:
            seen.setdefault((key, w.path), []).append(where)
    for (pid, state), where in addon_hits.items():
        out.append(_addon_issue_obj(pid, state, where, CAT_WIDGETS, 'ودجات'))
    for (_key, path), where in seen.items():
        if len(where) > 1:
            out.append(Issue('widget_duplicate', CAT_WIDGETS, LOW, 'ودجت مكرر في نفس القسم',
                             'نفس المصدر يظهر %d مرات: %s' % (len(where), _names(where, 3)),
                             'احذف النسخ الزائدة من إدارة الودجات.', detail=path))
    limit = int(scan.ctx.setting('widgets_per_page_warn', 15))
    for (menu_name, _parent), n in per_container.items():
        if n > limit:
            out.append(Issue('widgets_many', CAT_PERF, LOW, 'عدد كبير من الودجات في صفحة واحدة (%d)' % n,
                             'كل ودجت يُحمَّل عند فتح الصفحة؛ العدد الكبير يبطئ الرئيسية على الأجهزة الضعيفة.',
                             'أخفِ الودجات التي لا تستخدمها.', detail=menu_name))
    return out


# ---------------------------------------------------------------- settings files
def check_settings_files(scan):
    out, kodi = [], scan.kodi
    sf = scan.skin.settings_file()
    if os.path.isfile(sf):
        err = safeio.check_xml(sf)
        if err:
            out.append(Issue('skin_settings_corrupt', CAT_SETTINGS, HIGH, 'ملف إعدادات السكن تالف',
                             'كودي سيتجاهل تخصيصاتك (%s).' % err,
                             'من إعدادات السكن اختر «إعادة ضبط الإعدادات»، أو احذف الملف وأعد تشغيل كودي '
                             'ليُنشئه من جديد (كودي يكتب هذا الملف بنفسه، لذلك لا تعدّله الإضافة).'))
    adv = kodi.translate('special://userdata/advancedsettings.xml')
    if os.path.isfile(adv):
        err = safeio.check_xml(adv)
        if err:
            out.append(Issue('advancedsettings_corrupt', CAT_SETTINGS, HIGH, 'ملف advancedsettings.xml تالف',
                             'كودي يتجاهل الملف كله عند وجود خطأ (%s).' % err,
                             'صحّح الخطأ في السطر المذكور أو احذف الملف إن لم تكن تحتاجه.'))
    return out


# ---------------------------------------------------------------- kodi.log
def check_log(scan):
    out = []
    lines = logscan.tail(scan.kodi.translate('special://logpath/kodi.log'))
    if lines is None:
        return out
    res = logscan.scan(lines)
    scan.log_summary = res
    widget_sources = set(plugin_id(w.path) for w in scan.widgets() if plugin_id(w.path))
    if res['includes']:
        out.append(Issue('log_includes', CAT_HOME, MEDIUM, 'السكن يطلب أجزاء غير موجودة (%d)' % len(res['includes']),
                         'من سجل كودي: %s. غالباً بسبب ملف الرئيسية المولَّد القديم أو الناقص.' % _names(res['includes']),
                         'إعادة توليد الرئيسية.', fix='rebuild_home' if scan.skin.can_rebuild() else None,
                         auto_safe=True))
    if res['xml']:
        out.append(Issue('log_xml', CAT_XML, MEDIUM, 'أخطاء XML في سجل كودي (%d)' % sum(res['xml'].values()),
                         _names(res['xml'], 3), 'راجع «فحص السكن» لمعرفة الملف المقصود.'))
    for addon, n in sorted(res['python'].items(), key=lambda kv: -kv[1])[:6]:
        widget = addon in widget_sources
        out.append(Issue('log_python', CAT_WIDGETS if widget else CAT_ADDONS, MEDIUM if widget else LOW,
                         'أخطاء برمجية من الإضافة %s (%d)' % (addon, n),
                         'الإضافة توقفت بخطأ أثناء العمل%s.' % ('، وهي مصدر لودجات في الرئيسية' if widget else ''),
                         'حدّث الإضافة أو أعد ضبطها؛ اختبر ودجاتها من إدارة الودجات.', detail=addon))
    if res['dirs']:
        out.append(Issue('log_dirs', CAT_WIDGETS, MEDIUM, 'مسارات فشل تحميلها (%d)' % len(res['dirs']),
                         _names(res['dirs'], 3), 'اختبر الودجات المرتبطة من إدارة الودجات.'))
    return out


# ---------------------------------------------------------------- performance
def check_performance(scan):
    out, kodi, skin = [], scan.kodi, scan.skin
    if kodi.get_setting('debug.showloginfo') is True:
        out.append(Issue('debug_logging', CAT_PERF, LOW, 'سجل التصحيح (Debug) مفعّل',
                         'يكتب كودي كمية كبيرة في السجل ويبطئ الواجهة.', 'إيقاف سجل التصحيح.',
                         fix='disable_debug_log', auto_safe=True))
    for path, limit, title in (('special://logpath/kodi.log', 50, 'ملف السجل kodi.log كبير'),
                               ('special://database/Textures13.db', 1024, 'قاعدة الصور المصغرة كبيرة')):
        p = kodi.translate(path)
        try:
            mb = os.path.getsize(p) / 1048576.0
        except OSError:
            continue
        if mb > limit:
            out.append(Issue('big_file', CAT_PERF, LOW, '%s (%d م.ب)' % (title, mb),
                             'الملفات الكبيرة تبطئ بدء التشغيل والتصفح.',
                             'أعد تشغيل كودي لتصفير السجل، أو نظّف ذاكرة الصور من إعدادات كودي.', detail=path))
    heavy = {'Trailers.EnableAutoPlayback': 'تشغيل الإعلانات تلقائياً',
             'TMDbHelper.EnableBlur': 'تمويه الخلفية (Blur)'}
    for name, wanted, title in skin.light_settings():
        if name in heavy and kodi.cond('Skin.HasSetting(%s)' % name) != wanted:
            out.append(Issue('heavy_setting', CAT_PERF, LOW, 'إعداد ثقيل مفعّل: %s' % heavy[name],
                             'يستهلك المعالج وكرت الشاشة (والشبكة للإعلانات) ويبطئ التنقل على الأجهزة الضعيفة.',
                             '%s.' % title, fix='skin_setting', fix_args={'name': name, 'value': wanted}))
    return out


ALL_CHECKS = (
    ('support', check_support), ('dependencies', check_dependencies), ('generated', check_generated),
    ('menus', check_menus), ('widgets', check_widgets), ('settings', check_settings_files),
    ('xml', check_skin_xml), ('log', check_log), ('performance', check_performance),
)
QUICK_CHECKS = ('support', 'dependencies', 'generated', 'menus', 'widgets', 'settings')
