# -*- coding: utf-8 -*-
"""Reads the tail of kodi.log and groups the errors that matter for the skin and widgets."""
import io
import os
import re

TAIL_BYTES = 2 * 1024 * 1024
_ERR = re.compile(r'(?:^|\s)(?:error|ERROR|fatal|FATAL)\s*(?:<[^>]*>)?\s*:\s*(.*)$')
_ADDON_IN_TRACE = re.compile(r'addons[\\/]+([a-z0-9_.\-]+)[\\/]', re.I)
_INCLUDE = re.compile(r'invalid include:?\s*"?([^"\s]+)', re.I)
_DIR = re.compile(r'GetDirectory[^(]*\(([^)]+)\)\s*-?\s*failed|Error getting\s+(\S+)', re.I)


def tail(path, size=TAIL_BYTES):
    try:
        with io.open(path, 'rb') as f:
            f.seek(0, os.SEEK_END)
            end = f.tell()
            f.seek(max(0, end - size))
            data = f.read()
    except (IOError, OSError):
        return None
    return data.decode('utf-8', 'replace').splitlines()


def short(text, n=140):
    text = re.sub(r'(token|api_key|apikey|password|pass|key)=([^&\s]+)', r'\1=***', text, flags=re.I)
    return text if len(text) <= n else text[:n - 1] + '…'


def scan(lines):
    """Group errors: {'includes': {name: n}, 'dirs': {path: n}, 'python': {addon: n},
    'xml': {msg: n}, 'other': {msg: n}, 'total': n}"""
    out = {'includes': {}, 'dirs': {}, 'python': {}, 'xml': {}, 'other': {}, 'total': 0}
    if not lines:
        return out

    def bump(group, key):
        out[group][key] = out[group].get(key, 0) + 1

    i, n = 0, len(lines)
    while i < n:
        line = lines[i]
        if 'EXCEPTION Thrown' in line or 'Traceback (most recent call last)' in line:
            found = None
            for j in range(i + 1, min(n, i + 40)):
                m = _ADDON_IN_TRACE.search(lines[j])
                if m:
                    found = m.group(1)
                if j > i + 1 and _ERR.search(lines[j]) and 'File "' not in lines[j] and found:
                    break
            bump('python', found or 'غير معروف')
            out['total'] += 1
            i += 1
            continue
        m = _ERR.search(line)
        if m:
            msg = m.group(1).strip()
            out['total'] += 1
            inc = _INCLUDE.search(msg)
            d = _DIR.search(msg)
            if inc:
                bump('includes', inc.group(1))
            elif d:
                bump('dirs', short((d.group(1) or d.group(2) or '').strip()))
            elif '.xml' in msg.lower() or 'xml error' in msg.lower():
                bump('xml', short(msg))
            elif not msg.startswith(('Previous line repeats', '"')):
                bump('other', short(re.sub(r'\d+', '#', msg), 100))
        i += 1
    return out
