# -*- coding: utf-8 -*-
"""Ready-made comfort/performance profiles.

Only settings that are confirmed to exist in the installed skin are touched, through Kodi's own
Skin.SetBool / Skin.Reset (never by editing the skin's settings.xml). The previous value of everything
changed is stored, so "undo" brings the exact previous state back."""
import json

from resources.lib.core import safeio

UNDO_FILE = 'ux_undo.json'

# Kodi settings (JSON-RPC Settings.*) used by the profiles
ZOOM = 'lookandfeel.skinzoom'          # percent, -20..20
RSS = 'lookandfeel.enablerssfeeds'


class SkinSettings(object):
    def __init__(self, ctx):
        self.ctx = ctx
        self.kodi = ctx.kodi
        self.undo_path = ctx.path(UNDO_FILE)

    def _undo(self):
        data, _ = safeio.read_json(self.undo_path)
        return data if isinstance(data, dict) else {'skin': {}, 'kodi': {}}

    def _save_undo(self, data):
        safeio.atomic_write(self.undo_path, json.dumps(data, ensure_ascii=False), safeio.validate_json_text)

    def state(self, name):
        return self.kodi.cond('Skin.HasSetting(%s)' % name)

    def apply(self, pairs, reason):
        """pairs: [(skin_bool_setting, wanted)]. Remembers the first-known previous value of each."""
        undo = self._undo()
        bucket = undo.setdefault('skin', {}).setdefault(self.ctx.skin.id, {})
        changed = []
        for name, wanted in pairs:
            if not self.ctx.skin.has_skin_setting(name):
                continue
            current = self.state(name)
            if current == wanted:
                continue
            bucket.setdefault(name, current)
            self.kodi.builtin('Skin.SetBool(%s)' % name if wanted else 'Skin.Reset(%s)' % name)
            changed.append('%s=%s' % (name, 'on' if wanted else 'off'))
        self._save_undo(undo)
        if changed:
            self.ctx.changes.add('skin_settings', '%s: %s' % (reason, '، '.join(changed)))
        return changed

    def apply_kodi(self, values, reason):
        """values: {kodi_setting_id: value}"""
        undo = self._undo()
        bucket = undo.setdefault('kodi', {})
        changed = []
        for sid, value in values.items():
            current = self.kodi.get_setting(sid)
            if current is None or current == value:
                continue
            bucket.setdefault(sid, current)
            self.kodi.set_setting(sid, value)
            changed.append('%s=%s' % (sid, value))
        self._save_undo(undo)
        if changed:
            self.ctx.changes.add('kodi_settings', '%s: %s' % (reason, '، '.join(changed)))
        return changed

    def pending_undo(self):
        u = self._undo()
        return len(u.get('skin', {}).get(self.ctx.skin.id, {})) + len(u.get('kodi', {}))

    def undo_all(self):
        u = self._undo()
        done = []
        for name, was in u.get('skin', {}).get(self.ctx.skin.id, {}).items():
            self.kodi.builtin('Skin.SetBool(%s)' % name if was else 'Skin.Reset(%s)' % name)
            done.append(name)
        for sid, was in u.get('kodi', {}).items():
            try:
                self.kodi.set_setting(sid, was)
                done.append(sid)
            except Exception as exc:
                self.kodi.log('undo %s failed: %s' % (sid, exc))
        u.get('skin', {}).pop(self.ctx.skin.id, None)
        u['kodi'] = {}
        self._save_undo(u)
        if done:
            self.ctx.changes.add('ux_undo', 'استعادة الإعدادات السابقة: %s' % '، '.join(done))
        return done


def profiles(ctx):
    """[(id, title, description, skin_pairs, kodi_values)] — only what this skin/Kodi supports."""
    light = [(k, v) for k, v, _t in ctx.skin.light_settings()]
    light_titles = '، '.join(t for _k, _v, t in ctx.skin.light_settings()) or 'لا توجد إعدادات مدعومة في هذا السكن'
    out = [
        ('light', 'وضع خفيف للأجهزة الضعيفة',
         'يقلل الحركات والمؤثرات الثقيلة: %s. ويوقف شريط RSS.' % light_titles, light, {RSS: False}),
        ('tv_large', 'وضع التلفاز المريح (تكبير)',
         'يكبّر الواجهة والخطوط 10% ليسهل القراءة من بعيد، ويوقف التمرير التلقائي للنصوص.',
         [(k, v) for k, v in light if k in ('Textboxes.DisableAutoscroll', 'Labels.Autoscroll')], {ZOOM: 10}),
        ('tv_xlarge', 'تكبير كبير',
         'يكبّر الواجهة 16% — للشاشات الصغيرة أو المسافات البعيدة.', [], {ZOOM: 16}),
        ('normal_zoom', 'حجم الواجهة الأصلي', 'يعيد التكبير إلى 0%.', [], {ZOOM: 0}),
    ]
    return out
