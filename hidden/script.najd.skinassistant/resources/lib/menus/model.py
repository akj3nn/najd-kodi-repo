# -*- coding: utf-8 -*-
"""Reading and editing skinvariables menus.

A location (`loc`) is a tuple addressing an item inside a menu:
    (3,)                      -> 4th top-level item
    (3, 'widgets', 0)         -> its first widget
    (3, 'submenu', 1)         -> its second submenu item
Edits happen on an in-memory copy; nothing touches disk until `MenuEditor.save()`,
which backs the file up, validates, writes atomically, clears skinvariables' cache and logs it."""
import copy
import os
import random

from resources.lib.core import safeio
from resources.lib.skins.base import load_json_list

CHILD_KEYS = ('submenu', 'widgets')


def is_disabled(item):
    return str(item.get('disabled', '')).lower() == 'true'


def new_guid(existing):
    while True:
        g = 'guid-%08x' % random.randrange(16 ** 8)
        if g not in existing:
            return g


def all_guids(items):
    out = set()
    for _loc, it, _kind, _depth in walk(items):
        if it.get('guid'):
            out.add(it['guid'])
    return out


def walk(items, prefix=(), kind='item', depth=0):
    """Yield (loc, item, kind, depth) for every item, children included.
    kind is 'item' for top-level entries, else 'submenu' / 'widgets'."""
    for i, it in enumerate(items or []):
        if not isinstance(it, dict):
            continue
        loc = prefix + (i,)
        yield loc, it, kind, depth
        for key in CHILD_KEYS:
            children = it.get(key)
            if isinstance(children, list):
                for sub in walk(children, loc + (key,), key, depth + 1):
                    yield sub


def container(items, loc):
    """(list_holding_the_item, index) for loc."""
    lst = items
    for step in range(0, len(loc) - 1, 2):
        lst = lst[loc[step]].setdefault(loc[step + 1], [])
    return lst, loc[-1]


def get(items, loc):
    lst, i = container(items, loc)
    return lst[i]


class Menu(object):
    """A loaded menu. source: 'user' | 'default' | 'none'. user_error is set when the user's file is broken."""

    def __init__(self, ref):
        self.ref = ref
        self.user_error = None
        self.items, self.source = self._load()

    def _load(self):
        data, err = load_json_list(self.ref.user_path)
        if data is not None:
            return data, 'user'
        if err != 'missing':
            self.user_error = err
        data, err = load_json_list(self.ref.default_path)
        if data is not None:
            return data, 'default'
        return [], 'none'

    @property
    def enabled_items(self):
        return [it for it in self.items if isinstance(it, dict) and not is_disabled(it)]

    def widgets(self):
        """[(loc, widget_item, parent_item_or_None)] for every widget in this menu."""
        out = []
        for loc, it, kind, _d in walk(self.items):
            if kind == 'widgets':
                out.append((loc, it, get(self.items, loc[:-2])))
            elif self.ref.kind == 'widgets' and len(loc) == 1:
                out.append((loc, it, None))
        return out


class MenuEditor(object):
    """Staged edits on one menu with a before/after preview."""

    def __init__(self, ctx, ref):
        self.ctx = ctx
        self.ref = ref
        self.menu = Menu(ref)
        self.original = copy.deepcopy(self.menu.items)
        self.items = copy.deepcopy(self.menu.items)
        self.ops = []

    # ---------- edits ----------
    def _note(self, text):
        self.ops.append(text)

    def label(self, it):
        return self.ctx.kodi.localize(it.get('label', '')) or '(بدون اسم)'

    def add(self, parent_loc, key, item):
        """Append `item` under parent_loc[key], or at top level when parent_loc is None."""
        item = dict(item)
        item.setdefault('icon', '')
        item.setdefault('target', '')
        item['guid'] = new_guid(all_guids(self.items))
        if parent_loc is None:
            self.items.append(item)
            loc = (len(self.items) - 1,)
        else:
            lst = get(self.items, parent_loc).setdefault(key, [])
            lst.append(item)
            loc = tuple(parent_loc) + (key, len(lst) - 1)
        self._note('إضافة «%s»' % self.label(item))
        return loc

    def remove(self, loc):
        lst, i = container(self.items, loc)
        it = lst.pop(i)
        self._note('حذف «%s»' % self.label(it))
        return it

    def move(self, loc, delta):
        lst, i = container(self.items, loc)
        j = i + delta
        if j < 0 or j >= len(lst):
            return loc
        lst[i], lst[j] = lst[j], lst[i]
        self._note('نقل «%s» %s' % (self.label(lst[j]), 'للأعلى' if delta < 0 else 'للأسفل'))
        return tuple(loc[:-1]) + (j,)

    def move_to(self, loc, new_index):
        lst, i = container(self.items, loc)
        new_index = max(0, min(new_index, len(lst) - 1))
        it = lst.pop(i)
        lst.insert(new_index, it)
        self._note('نقل «%s» إلى الموضع %d' % (self.label(it), new_index + 1))
        return tuple(loc[:-1]) + (new_index,)

    def set(self, loc, key, value):
        it = get(self.items, loc)
        old = it.get(key, '')
        if value in (None, ''):
            it.pop(key, None)
        else:
            it[key] = value
        if old != (value or ''):
            self._note('«%s»: %s ← %s' % (self.label(it), key, value if value not in (None, '') else '(افتراضي)'))

    def set_disabled(self, loc, disabled):
        self.set(loc, 'disabled', 'True' if disabled else '')

    def replace_all(self, items, note):
        self.items = copy.deepcopy(items)
        self._note(note)

    # ---------- preview ----------
    @property
    def dirty(self):
        return self.items != self.original

    def outline(self, items):
        lines = []
        for _loc, it, kind, depth in walk(items):
            mark = {'item': '•', 'submenu': '↳', 'widgets': '▦'}[kind]
            state = '  (مخفي)' if is_disabled(it) else ''
            extra = ''
            if kind == 'widgets' or self.ref.kind == 'widgets':
                bits = [it.get('widget_style') or '', it.get('widget_limit') and 'حد %s' % it['widget_limit'] or '']
                extra = '  [%s]' % '، '.join(b for b in bits if b) if any(bits) else ''
            lines.append('%s%s %s%s%s' % ('    ' * depth, mark, self.label(it), extra, state))
        return lines

    def preview(self):
        before, after = self.outline(self.original), self.outline(self.items)
        text = ['[B]التغييرات (%d):[/B]' % len(self.ops)] + ['  - ' + o for o in self.ops]
        text += ['', '[B]بعد التطبيق:[/B]'] + (after or ['(فارغة)'])
        text += ['', '[B]قبل:[/B]'] + (before or ['(فارغة)'])
        return '[CR]'.join(text)

    # ---------- save ----------
    def save(self, reason=None):
        """Back up, write and log. Returns the backup id."""
        if not self.dirty:
            return None
        reason = reason or 'تعديل %s' % self.ref.title
        sid = self.ctx.backups.snapshot([self.ref.user_path], reason)
        safeio.write_json(self.ref.user_path, self.items)
        self.ctx.skin.after_menu_write(self.ref)
        self.ctx.changes.add('menu_edit', '%s: %s' % (self.ref.title, '، '.join(self.ops[:12])), backup=sid)
        self.original = copy.deepcopy(self.items)
        self.ops = []
        return sid


def write_menu_file(ctx, ref, items, reason):
    """Replace a whole menu file (used by repairs and layouts) with backup and logging."""
    sid = ctx.backups.snapshot([ref.user_path], reason)
    safeio.write_json(ref.user_path, items)
    ctx.skin.after_menu_write(ref)
    ctx.changes.add('menu_write', '%s: %s' % (ref.title, reason), backup=sid)
    return sid


def park_menu_file(ctx, ref, reason):
    """Move the user's copy into a backup so the skin falls back to its default menu."""
    if not os.path.isfile(ref.user_path):
        return None
    sid = ctx.backups.snapshot([ref.user_path], reason)
    os.remove(ref.user_path)      # a verified copy is in the snapshot
    ctx.skin.after_menu_write(ref)
    ctx.changes.add('menu_reset', '%s: %s' % (ref.title, reason), backup=sid)
    return sid
