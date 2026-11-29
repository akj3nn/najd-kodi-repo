# -*- coding: utf-8 -*-
"""The «حل مشكلة الرئيسية» screen (see repair.doctor)."""
from resources.lib.core.issues import CRITICAL, HIGH
from resources.lib.diagnostics.engine import DiagnosticEngine
from resources.lib.repair import doctor as D
from resources.lib.repair.engine import FIXERS, RepairEngine
from resources.lib.ui.base import DIM, GOOD, WARN, Row, View, action, header, info

RELOADS = ('rebuild_home', 'clear_menu_cache', 'reset_all_menus', 'reset_skin_settings', 'reload_skin')


class DoctorView(View):
    title = 'حل مشكلة الرئيسية'
    hint = 'اختر ما تراه، وسأفحص الأسباب المحتملة ثم أعطيك الحلول بالترتيب من الأخف للأقوى.'

    def __init__(self, c):
        View.__init__(self, c)
        self.doc = D.Doctor(self.ctx)

    def rows(self):
        st = self.doc.state()
        if not st:
            out = [header('ما المشكلة التي تراها؟')]
            for sid, title, _checks, advice, _steps in D.SYMPTOMS:
                out.append(Row(title, '', advice, 'g_alert.png', WARN if sid != 'unknown' else '',
                               click=(lambda s=sid: self.start(s))))
            return out
        sid, title, _checks, advice, steps = D.symptom(st['symptom'])
        done = st.get('done', [])
        out = [info('المشكلة: %s' % title, '', advice, WARN, 'g_alert.png')]
        rep = DiagnosticEngine(self.ctx).last()
        issues = rep['issues'] if rep else []
        serious = [i for i in issues if i.severity in (CRITICAL, HIGH) or i.fix]
        out.append(header('ما وجده الفحص (%d)' % len(issues)))
        if not issues:
            out.append(info('لم يجد الفحص سبباً واضحاً', '', 'جرّب خطوات الحل بالترتيب.', DIM, 'g_check.png'))
        safe = [i for i in issues if i.auto_safe]
        if safe:
            out.append(action('إصلاح كل ما وُجد بأمان (%d)' % len(safe), self.fix_found,
                              '، '.join(sorted(set(RepairEngine(self.ctx).title(i) for i in safe))), icon='g_wrench.png'))
        out.extend(self.c.issue_row(i) for i in (serious or issues)[:12])
        out.append(header('خطوات الحل بالترتيب'))
        nxt = self.doc.next_step()
        for n, step in enumerate(steps, 1):
            t, desc = D.STEPS[step]
            if step in done:
                out.append(Row('%d. %s' % (n, t), 'جُرّبت', desc, 'g_check.png', GOOD, click=(lambda s=step: self.run(s))))
            elif step == nxt:
                out.append(action('%d. %s' % (n, t), (lambda s=step: self.run(s)), desc, 'الخطوة التالية',
                                  icon='g_wrench.png'))
            else:
                out.append(Row('%d. %s' % (n, t), '', desc, 'g_wrench.png', DIM, click=(lambda s=step: self.run(s))))
        out.append(header('النتيجة'))
        out.append(action('انحلت المشكلة', self.solved, icon='g_check.png'))
        out.append(action('لم تنحل — أنشئ تقريراً لمن يساعدني', self.report,
                          'ملف فيه نسخة كودي والسكن وكل ما وجده الفحص وأخطاء السجل والخطوات التي جُرّبت.', icon='g_log.png'))
        out.append(action('اختيار مشكلة أخرى', self.restart, icon='g_undo.png'))
        return out

    # ---------- actions ----------
    def start(self, sid):
        def work(progress):
            return self.doc.start(sid, progress)

        def done(issues):
            self.d.notify('اكتمل الفحص: %d سبب محتمل' % len(issues) if issues else 'لم يجد الفحص سبباً واضحاً')
            self.c.refresh()
        self.c.host.run_async('جارٍ فحص الأسباب المحتملة…', work, done)

    def fix_found(self):
        self.c.auto_fix()
        self.c.refresh()

    def run(self, step):
        t, desc = D.STEPS[step]
        reload_note = '[CR][CR]سيُعاد تحميل السكن وتُغلق النافذة. افتح المساعد بعدها لتكمل من هنا.' \
            if step in RELOADS else ''
        if not self.d.yesno(t, '%s%s[CR][CR]تنفيذ؟' % (desc, reload_note), yes='تنفيذ', no='إلغاء'):
            return
        self.doc.mark(step)
        if step == 'test_widgets':
            return self.c.test_all_widgets()
        if step == 'reload_widgets':
            self.ctx.skin.reload_widgets()
            return self.d.notify('طُلب تحديث الودجات. ارجع للرئيسية وانظر.')
        if step == 'light':
            from resources.lib.ux.presets import SkinSettings, profiles
            p = next(p for p in profiles(self.ctx) if p[0] == 'light')
            ss = SkinSettings(self.ctx)
            n = len(ss.apply(p[3], p[1]) + ss.apply_kodi(p[4], p[1]))
            return self.d.notify('طُبّق الوضع الخفيف (%d تغيير)' % n)
        if step in RELOADS:
            self.c.close()
        try:
            msg = FIXERS[step][1](self.ctx)
            self.d.notify(msg)
        except Exception as exc:
            self.d.ok(t, 'تعذّر التنفيذ:[CR]%s' % exc)

    def solved(self):
        st = self.doc.state() or {}
        done = st.get('done', [])
        self.doc.finish(True, done[-1] if done else None)
        self.d.notify('ممتاز! سُجّل الحل في «سجل الأخطاء».')
        self.c.back() or self.c.refresh()

    def report(self):
        path = self.doc.report()
        from resources.lib.core.safeio import read_text
        self.d.text('التقرير محفوظ في: %s' % path, read_text(path))

    def restart(self):
        self.doc.finish(False)
        self.c.refresh()
