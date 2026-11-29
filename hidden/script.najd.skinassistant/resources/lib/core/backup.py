# -*- coding: utf-8 -*-
"""File snapshots with integrity hashes and rollback.

A snapshot records, for each target file, whether it existed and a copy of its bytes.
Restoring a snapshot first snapshots the current state (so a restore can itself be undone);
a file that did not exist at snapshot time is moved into that safety snapshot, never deleted."""
import hashlib
import io
import json
import os
import shutil
import time

MANIFEST = 'manifest.json'


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(65536), b''):
            h.update(chunk)
    return h.hexdigest()


class BackupError(Exception):
    pass


class BackupManager(object):
    def __init__(self, root, keep=30):
        self.root = root
        self.keep = keep

    # ---------- create ----------
    def _new_id(self):
        base = time.strftime('%Y%m%d-%H%M%S')
        sid, n = base, 1
        while os.path.exists(os.path.join(self.root, sid)):
            n += 1
            sid = '%s-%d' % (base, n)
        return sid

    def snapshot(self, paths, reason, kind='auto'):
        """Copy every path (existing or not) into a new snapshot. Returns the snapshot id."""
        paths = sorted(set(p for p in paths if p))
        sid = self._new_id()
        folder = os.path.join(self.root, sid)
        os.makedirs(folder)
        files = []
        for i, p in enumerate(paths):
            entry = {'path': p, 'existed': os.path.isfile(p)}
            if entry['existed']:
                blob = '%03d.bin' % i
                shutil.copy2(p, os.path.join(folder, blob))
                entry['blob'] = blob
                entry['sha256'] = sha256(p)
                if sha256(os.path.join(folder, blob)) != entry['sha256']:
                    shutil.rmtree(folder, ignore_errors=True)
                    raise BackupError('backup copy does not match the original: %s' % p)
            files.append(entry)
        manifest = {'id': sid, 'time': time.time(), 'reason': reason, 'kind': kind, 'files': files}
        with io.open(os.path.join(folder, MANIFEST), 'w', encoding='utf-8') as f:
            f.write(json.dumps(manifest, ensure_ascii=False, indent=2))
        self.prune()
        return sid

    # ---------- read ----------
    def manifest(self, sid):
        try:
            with io.open(os.path.join(self.root, sid, MANIFEST), 'r', encoding='utf-8') as f:
                return json.loads(f.read())
        except (IOError, OSError, ValueError):
            return None

    def list(self):
        if not os.path.isdir(self.root):
            return []
        out = [self.manifest(d) for d in os.listdir(self.root)]
        return sorted([m for m in out if m], key=lambda m: m['time'], reverse=True)

    def verify(self, sid):
        """List of problems; empty when every stored copy still matches its hash."""
        m = self.manifest(sid)
        if not m:
            return ['manifest missing']
        bad = []
        for e in m['files']:
            if not e['existed']:
                continue
            blob = os.path.join(self.root, sid, e['blob'])
            if not os.path.isfile(blob) or sha256(blob) != e['sha256']:
                bad.append(e['path'])
        return bad

    def latest_for(self, path, good=None):
        """Newest stored copy of `path` (optionally passing `good(blob_path)`), as a blob path."""
        for m in self.list():
            for e in m['files']:
                if e['path'] == path and e['existed']:
                    blob = os.path.join(self.root, m['id'], e['blob'])
                    if os.path.isfile(blob) and (good is None or good(blob)):
                        return blob
        return None

    # ---------- restore ----------
    def restore(self, sid):
        m = self.manifest(sid)
        if not m:
            raise BackupError('snapshot not found: %s' % sid)
        bad = self.verify(sid)
        if bad:
            raise BackupError('snapshot is damaged: %s' % ', '.join(bad))
        safety = self.snapshot([e['path'] for e in m['files']], 'قبل الاستعادة من %s' % sid, kind='pre-restore')
        safety_dir = os.path.join(self.root, safety)
        for e in m['files']:
            p = e['path']
            if e['existed']:
                folder = os.path.dirname(p)
                if folder and not os.path.isdir(folder):
                    os.makedirs(folder)
                tmp = p + '.najd-tmp'
                shutil.copy2(os.path.join(self.root, sid, e['blob']), tmp)
                os.replace(tmp, p)
            elif os.path.isfile(p):
                # the file was created after the snapshot: park it in the safety snapshot
                shutil.move(p, os.path.join(safety_dir, 'created-' + os.path.basename(p)))
        return safety

    def prune(self):
        items = self.list()
        manual = [m for m in items if m.get('kind') == 'manual']
        others = [m for m in items if m.get('kind') != 'manual']
        for m in others[self.keep:] + manual[self.keep:]:
            shutil.rmtree(os.path.join(self.root, m['id']), ignore_errors=True)
