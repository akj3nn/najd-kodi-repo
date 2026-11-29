# -*- coding: utf-8 -*-
"""Save and restore whole home-screen layouts (all of the user's menu files for the current skin),
and apply the ready-made layouts that ship inside the skin."""
import io
import json
import os
import re
import shutil
import time

from resources.lib.core import safeio
from resources.lib.skins.base import load_json_list


def _safe_name(name):
    name = re.sub(r'[\\/:*?"<>|]+', '_', name).strip() or 'layout'
    return name[:60]


class Layouts(object):
    def __init__(self, ctx):
        self.ctx = ctx
        self.root = ctx.path('layouts', ctx.skin.id)

    def list(self):
        if not os.path.isdir(self.root):
            return []
        out = []
        for d in sorted(os.listdir(self.root)):
            meta, _ = safeio.read_json(os.path.join(self.root, d, 'layout.json'))
            if isinstance(meta, dict):
                meta['folder'] = os.path.join(self.root, d)
                out.append(meta)
        return sorted(out, key=lambda m: m.get('time', 0), reverse=True)

    def save(self, name):
        refs = [r for r in self.ctx.skin.menus()]
        folder = os.path.join(self.root, _safe_name(name))
        if os.path.isdir(folder):
            shutil.rmtree(folder)
        os.makedirs(folder)
        files = []
        for r in refs:
            src = r.user_path if os.path.isfile(r.user_path) else r.default_path
            data, err = load_json_list(src)
            if data is None:
                continue
            safeio.write_json(os.path.join(folder, r.filename), data)
            files.append(r.filename)
        meta = {'name': name, 'time': time.time(), 'skin': self.ctx.skin.id,
                'skin_version': self.ctx.skin.version, 'files': files}
        with io.open(os.path.join(folder, 'layout.json'), 'w', encoding='utf-8') as f:
            f.write(json.dumps(meta, ensure_ascii=False, indent=2))
        self.ctx.changes.add('layout_save', 'حفظ التخطيط «%s» (%d ملفات)' % (name, len(files)))
        return meta

    def delete(self, folder):
        if os.path.dirname(folder) == self.root and os.path.isdir(folder):
            shutil.rmtree(folder)
            self.ctx.changes.add('layout_delete', os.path.basename(folder))

    def apply_folder(self, folder, title):
        """Copy every menu JSON in `folder` over the user's menus (after a full backup). Returns backup id."""
        skin = self.ctx.skin
        files = [f for f in os.listdir(folder) if f.startswith(skin.PREFIX) and f.endswith('.json')]
        payload = []
        for f in files:
            data, err = load_json_list(os.path.join(folder, f))
            if data is None:
                raise ValueError('ملف تالف في التخطيط: %s (%s)' % (f, err))
            payload.append((f, data))
        if not payload:
            raise ValueError('لا توجد قوائم في هذا التخطيط')
        targets = [os.path.join(skin.nodes_dir, f) for f, _d in payload]
        sid = self.ctx.backups.snapshot(targets, 'قبل تطبيق التخطيط «%s»' % title)
        refs = dict((r.filename, r) for r in skin.menus())
        for f, data in payload:
            safeio.write_json(os.path.join(skin.nodes_dir, f), data)
            skin.after_menu_write(refs.get(f) or skin.menu_ref(skin._menu_name(f)))
        self.ctx.changes.add('layout_apply', 'تطبيق التخطيط «%s» (%d ملفات)' % (title, len(payload)), backup=sid)
        return sid
