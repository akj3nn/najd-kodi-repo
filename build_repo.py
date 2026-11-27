#!/usr/bin/env python3
"""Rebuild the Kodi repository from the add-on folders in src/.

    python3 build_repo.py            # then commit and push

For every add-on in src/: zips it to repo/<id>/<id>-<version>.zip (old zips are kept,
so users can roll back), copies its icon, then writes repo/addons.xml + .md5 and the
index.html that Kodi's file manager reads."""
import hashlib, os, re, shutil, zipfile
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC, REPO = os.path.join(ROOT, 'src'), os.path.join(ROOT, 'repo')
SKIP = ('__pycache__', '.git', 'tests')

os.makedirs(REPO, exist_ok=True)
parts = []
for aid in sorted(os.listdir(SRC)):
    d = os.path.join(SRC, aid)
    xml_path = os.path.join(d, 'addon.xml')
    if not os.path.isfile(xml_path):
        continue
    raw = open(xml_path, encoding='utf-8').read()
    root = ET.fromstring(raw.encode('utf-8'))
    assert root.get('id') == aid, 'folder name must equal the add-on id: %s' % aid
    ver = root.get('version')
    out = os.path.join(REPO, aid)
    os.makedirs(out, exist_ok=True)
    zpath = os.path.join(out, '%s-%s.zip' % (aid, ver))
    with zipfile.ZipFile(zpath, 'w', zipfile.ZIP_DEFLATED) as z:
        for base, dirs, files in os.walk(d):
            dirs[:] = sorted(x for x in dirs if x not in SKIP)
            for f in sorted(files):
                if f.endswith(('.pyc', '.pyo')):
                    continue
                full = os.path.join(base, f)
                z.write(full, os.path.join(aid, os.path.relpath(full, d)))
    for art in ('icon.png', 'fanart.jpg'):
        if os.path.exists(os.path.join(d, art)):
            shutil.copy(os.path.join(d, art), os.path.join(out, art))
    parts.append(re.sub(r'^\s*<\?xml[^>]*\?>\s*', '', raw).strip())
    print('%-28s %s' % (aid, ver))

addons = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<addons>\n' + '\n\n'.join(parts) + '\n</addons>\n'
open(os.path.join(REPO, 'addons.xml'), 'w', encoding='utf-8').write(addons)
open(os.path.join(REPO, 'addons.xml.md5'), 'w').write(hashlib.md5(addons.encode('utf-8')).hexdigest())

# a plain page with a link to the repository zip, for Kodi's "Install from zip file"
rid = 'repository.najd'
rv = ET.parse(os.path.join(SRC, rid, 'addon.xml')).getroot().get('version')
rz = '%s-%s.zip' % (rid, rv)
shutil.copy(os.path.join(REPO, rid, rz), os.path.join(ROOT, rz))
for old in os.listdir(ROOT):
    if old.startswith(rid + '-') and old.endswith('.zip') and old != rz:
        os.remove(os.path.join(ROOT, old))
open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(
    '<!DOCTYPE html>\n<html><body>\n<a href="%s">%s</a>\n</body></html>\n' % (rz, rz))
print('ok')
