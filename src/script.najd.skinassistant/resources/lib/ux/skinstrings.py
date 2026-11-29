# -*- coding: utf-8 -*-
"""Resolve the skin's own $LOCALIZE[31xxx] labels by reading its strings.po (Arabic first)."""
import io
import os
import re

LANGS = ('resource.language.ar_sa', 'resource.language.en_gb')
_ENTRY = re.compile(r'msgctxt\s+"#(\d+)"\s*\nmsgid\s+"((?:[^"\\]|\\.)*)"\s*\nmsgstr\s+"((?:[^"\\]|\\.)*)"')


def parse_po(path):
    try:
        with io.open(path, 'r', encoding='utf-8', errors='ignore') as f:
            text = f.read()
    except (IOError, OSError):
        return {}
    out = {}
    for num, msgid, msgstr in _ENTRY.findall(text):
        v = (msgstr or msgid).replace('\\"', '"')
        if v:
            out[int(num)] = v
    return out


class SkinStrings(object):
    def __init__(self, kodi, skin_path):
        self.kodi = kodi
        self.table = {}
        for lang in reversed(LANGS):        # Arabic overrides English
            self.table.update(parse_po(os.path.join(skin_path, 'language', lang, 'strings.po')))

    def get(self, num):
        if num in self.table:
            return self.table[num]
        if 31000 <= num < 32000:
            return ''                 # a skin id this skin does not define
        try:
            import xbmc
            return xbmc.getLocalizedString(num) or ''
        except Exception:
            return ''

    def resolve(self, text):
        """Label text as the user would see it. Unresolvable skin tokens are dropped."""
        if not text:
            return ''
        text = re.sub(r'\$LOCALIZE\[(\d+)\]', lambda m: self.get(int(m.group(1))), text)
        text = re.sub(r'\$(?:VAR|INFO|PARAM|EXP|ADDON|ESCINFO)\[[^\]]*\]', '', text)
        text = re.sub(r'\[/?(?:CAPITALIZE|UPPERCASE|LOWERCASE|B|I|LIGHT)\]', '', text)
        return re.sub(r'\s+', ' ', text).strip(' >•-')
