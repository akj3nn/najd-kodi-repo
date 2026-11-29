# -*- coding: utf-8 -*-
"""Append-only record of every change the add-on made (JSON lines)."""
import io
import json
import os
import time

MAX_LINES = 2000


class ChangeLog(object):
    def __init__(self, path):
        self.path = path

    def add(self, action, detail='', backup=None, ok=True):
        entry = {'time': time.time(), 'action': action, 'detail': detail, 'backup': backup, 'ok': ok}
        folder = os.path.dirname(self.path)
        if folder and not os.path.isdir(folder):
            os.makedirs(folder)
        with io.open(self.path, 'a', encoding='utf-8') as f:
            f.write(json.dumps(entry, ensure_ascii=False) + '\n')
        return entry

    def entries(self, limit=200):
        if not os.path.isfile(self.path):
            return []
        with io.open(self.path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        if len(lines) > MAX_LINES:
            with io.open(self.path, 'w', encoding='utf-8') as f:
                f.writelines(lines[-MAX_LINES:])
            lines = lines[-MAX_LINES:]
        out = []
        for line in reversed(lines[-limit:]):
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
        return out
