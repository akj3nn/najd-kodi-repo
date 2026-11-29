# -*- coding: utf-8 -*-
"""«حل مشكلة الرئيسية»: from a symptom to a fix, without knowing the cause.

1. The user picks what they see (empty home, empty rows, freezing, ...).
2. The checks that can explain that symptom run, and what they find is listed with its repair.
3. If that is not enough, fixes are offered in order from the lightest to the strongest; each one is
   backed up and logged, and the user is asked whether the problem is gone before the next one.
4. When nothing helps, a report with everything found is written for whoever helps them.

The state (symptom, steps done) survives a skin reload, which several steps cause."""
import io
import json
import os
import time

from resources.lib.core import safeio
from resources.lib.diagnostics.engine import DiagnosticEngine

ALL = ('support', 'dependencies', 'generated', 'menus', 'widgets', 'settings', 'xml', 'log', 'performance')

# step id -> (title, what it does)
STEPS = {
    'rebuild_home': ('إعادة بناء الرئيسية', 'يولّد ملف الرئيسية من قوائمك من جديد ويعيد تحميل السكن. خفيف وآمن.'),
    'test_widgets': ('اختبار كل الودجات', 'يشغّل كل ودجت ويبيّن المعطل والبطيء والفارغ.'),
    'reload_widgets': ('إعادة تحميل الودجات', 'يطلب من السكن جلب محتوى الصفوف من جديد.'),
    'light': ('الوضع الخفيف', 'يوقف الحركات والمؤثرات الثقيلة (يمكن التراجع عنه من «تخصيص الواجهة»).'),
    'clear_menu_cache': ('مسح نسخ القوائم المؤقتة', 'Skin Variables تحتفظ بنسخ من القوائم في الذاكرة؛ قد تعرض أو '
                                                    'تكتب قوائم قديمة. تُمسح ثم تُبنى الرئيسية.'),
    'reset_all_menus': ('إرجاع كل القوائم لافتراضي السكن', 'يحذف تعديلاتك على القوائم بعد حفظها كاملة (تخطيط + نسخة '
                                                           'احتياطية). يحل أغلب أعطال القوائم التالفة أو المتعارضة.'),
    'reset_skin_settings': ('إعادة ضبط إعدادات السكن', 'يرجع كل إعدادات السكن للأصل بعد حفظ مظهرك كاملاً. آخر حل قبل '
                                                      'إعادة تثبيت السكن.'),
    'reload_skin': ('إعادة تحميل السكن', 'أخف من إعادة تشغيل كودي.'),
}

# id: (title, checks to run, advice, steps in order)
SYMPTOMS = (
    ('empty_home', 'الرئيسية فارغة: لا أقسام ولا ودجات',
     ('support', 'dependencies', 'generated', 'menus', 'xml', 'settings', 'log'),
     'أشهر الأسباب: ملف الرئيسية لم يُولَّد بعد تحديث السكن، أو Skin Variables معطلة، أو قائمة تالفة.',
     ('rebuild_home', 'clear_menu_cache', 'reset_all_menus', 'reset_skin_settings')),
    ('empty_rows', 'الأقسام موجودة لكن الصفوف فارغة',
     ('dependencies', 'widgets', 'log'),
     'الصف الفارغ قد يكون طبيعياً (قائمة «أكمل المشاهدة» بلا شيء). الأعطال الحقيقية: إضافة المصدر ناقصة أو معطلة أو '
     'قديمة، أو مسار خاطئ، أو انقطاع الإنترنت عن مصدر مثل TMDb.',
     ('test_widgets', 'reload_widgets', 'rebuild_home', 'reset_all_menus')),
    ('freeze', 'كودي يعلق أو يبطئ في الرئيسية',
     ('widgets', 'performance', 'log'),
     'غالباً من ودجات بطيئة أو كثيرة في صفحة واحدة، أو سجل التصحيح، أو خلفيات وحركات ثقيلة. مع Arctic Fuse 3: '
     'التجمّد عند التمرير السريع بين الصفوف المكدّسة خلل في كودي، تعالجه آخر نسخة من أدوات أبو كريم.',
     ('test_widgets', 'light', 'rebuild_home')),
    ('section', 'قسم لا يفتح أو يفتح فارغاً',
     ('dependencies', 'menus', 'widgets', 'generated'),
     'الأسباب: مسار القسم خاطئ، أو إضافته غير مثبتة، أو القسم بلا قائمة فرعية ولا ودجات.',
     ('rebuild_home', 'clear_menu_cache', 'reset_all_menus')),
    ('revert', 'تعديلاتي على القوائم ترجع كما كانت',
     ('generated', 'menus'),
     'تحدث عندما تكتب نسخة قديمة من القائمة محفوظة في الذاكرة فوق تعديلك، أو عندما تعيد أداة أخرى '
     '(مثل أدوات أبو كريم) ترتيب الأقسام، أو عندما لا تُعاد بناء الرئيسية بعد الحفظ.',
     ('clear_menu_cache', 'rebuild_home')),
    ('looks', 'شكل السكن أو ألوانه خربانة',
     ('dependencies', 'xml', 'settings', 'log'),
     'قد يكون ملف من ملفات السكن تالفاً (ترقيع أو تحديث ناقص)، أو إعدادات السكن متضاربة.',
     ('reload_skin', 'reset_skin_settings')),
    ('unknown', 'لا أعرف — افحص كل شيء',
     ALL,
     'فحص شامل لكل ما يمكن أن يعطّل الرئيسية.',
     ('rebuild_home', 'clear_menu_cache', 'reset_all_menus', 'reset_skin_settings')),
)


def symptom(sid):
    return next((s for s in SYMPTOMS if s[0] == sid), None)


class Doctor(object):
    STATE = 'doctor.json'
    KEEP = 24 * 3600

    def __init__(self, ctx):
        self.ctx = ctx
        self.path = ctx.path(self.STATE)

    # ---------- state ----------
    def state(self):
        data, _ = safeio.read_json(self.path)
        if not isinstance(data, dict) or time.time() - data.get('time', 0) > self.KEEP:
            return None
        return data

    def save(self, state):
        state['time'] = time.time()
        safeio.atomic_write(self.path, json.dumps(state, ensure_ascii=False), safeio.validate_json_text)

    def start(self, sid, progress=None):
        """Run the checks for a symptom and remember it. Returns the issues found."""
        sym = symptom(sid)
        issues = DiagnosticEngine(self.ctx).run(only=sym[2], progress=progress)
        self.save({'symptom': sid, 'done': [], 'found': len(issues)})
        return issues

    def mark(self, step):
        st = self.state() or {}
        done = st.get('done', [])
        if step not in done:
            done.append(step)
        st['done'] = done
        self.save(st)

    def finish(self, solved, step=None):
        st = self.state() or {}
        self.ctx.changes.add('doctor', '%s: %s' % (
            (symptom(st.get('symptom')) or ('', '؟'))[1], 'انحلت' + (' بعد «%s»' % STEPS[step][0] if step in STEPS else '')
            if solved else 'لم تنحل'))
        try:
            os.remove(self.path)
        except OSError:
            pass

    def next_step(self):
        st = self.state()
        if not st:
            return None
        for step in symptom(st['symptom'])[4]:
            if step not in st.get('done', []):
                return step
        return None

    # ---------- report ----------
    def report(self):
        """Write a plain-text report of everything known and return its path."""
        ctx, kodi, skin = self.ctx, self.ctx.kodi, self.ctx.skin
        st = self.state() or {}
        rep = DiagnosticEngine(ctx).last()
        kv = kodi.kodi_version()
        lines = ['تقرير مساعد سكن نجد — %s' % time.strftime('%Y-%m-%d %H:%M'), '',
                 'كودي: %s' % kv['full'], 'السكن: %s %s (%s)' % (skin.name, skin.version, skin.id)]
        ab = kodi.addon('plugin.program.abukarimtools')
        if ab:
            lines.append('أدوات أبو كريم: %s %s' % (ab.get('version'), 'مفعّلة' if ab.get('enabled') else 'معطلة'))
        sym = symptom(st.get('symptom'))
        if sym:
            lines.append('المشكلة: %s' % sym[1])
            lines.append('الخطوات التي جُرّبت: %s' % ('، '.join(STEPS[s][0] for s in st.get('done', [])) or 'لا شيء'))
        lines.append('')
        if rep:
            lines.append('نتيجة آخر فحص (%d):' % len(rep['issues']))
            for it in rep['issues']:
                lines.append('- [%s] %s — %s' % (it.severity, it.title, it.cause))
            if rep.get('failed_checks'):
                lines.append('فحوص لم تكتمل: %s' % '، '.join(rep['failed_checks']))
        from resources.lib.diagnostics import logscan
        log = logscan.tail(kodi.translate('special://logpath/kodi.log'))
        if log is not None:
            summary = logscan.scan(log)
            lines += ['', 'أخطاء سجل كودي (%d):' % summary['total']]
            for key in ('includes', 'dirs', 'python', 'xml', 'other'):
                for name, n in sorted(summary[key].items(), key=lambda kv: -kv[1])[:8]:
                    lines.append('- %s: %s ×%d' % (key, name, n))
        lines += ['', 'آخر تغييرات الإضافة:']
        for e in ctx.changes.entries(15):
            lines.append('- %s %s' % (time.strftime('%m-%d %H:%M', time.localtime(e.get('time', 0))), e.get('detail')))
        path = ctx.path('najd-report.txt')
        with io.open(path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines) + '\n')
        return path
