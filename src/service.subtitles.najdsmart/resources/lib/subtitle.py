# -*- coding: utf-8 -*-
"""Parse SRT / VTT / ASS / MicroDVD into cues and write SRT. Pure Python."""
import html
import re

_TIME = r'(\d{1,2}):(\d{1,2}):(\d{1,2})(?:[,.:](\d{1,3}))?'
_SRT_TIME = re.compile(_TIME + r'\s*-->\s*' + _TIME)
_VTT_SHORT = re.compile(r'(?:(\d{1,2}):)?(\d{1,2}):(\d{1,2})[.,](\d{1,3})\s*-->\s*'
                        r'(?:(\d{1,2}):)?(\d{1,2}):(\d{1,2})[.,](\d{1,3})')
_MICRODVD = re.compile(r'^\{(\d+)\}\{(\d*)\}(.*)$')
_ASS_TIME = re.compile(r'(\d+):(\d{1,2}):(\d{1,2})[.:](\d{1,2})')


class Cue(object):
    __slots__ = ('start', 'end', 'text')

    def __init__(self, start, end, text):
        self.start = int(start)
        self.end = int(end)
        self.text = text

    def __repr__(self):
        return 'Cue(%d,%d,%r)' % (self.start, self.end, self.text)


def _ms(h, m, s, frac):
    frac = (frac or '0')
    frac_ms = int(frac.ljust(3, '0')[:3])
    return ((int(h) * 60 + int(m)) * 60 + int(s)) * 1000 + frac_ms


def detect_format(text):
    head = text.lstrip('﻿ \r\n\t')[:4000]
    if head.startswith('WEBVTT'):
        return 'vtt'
    if '[Script Info]' in head or re.search(r'^Dialogue:', text, re.M):
        return 'ass'
    if _MICRODVD.match(head.split('\n', 1)[0].strip()):
        return 'microdvd'
    if _SRT_TIME.search(head):
        return 'srt'
    if _VTT_SHORT.search(head):
        return 'vtt'
    return 'unknown'


def parse_srt(text):
    cues = []
    lines = text.replace('\r\n', '\n').replace('\r', '\n').split('\n')
    i, n = 0, len(lines)
    while i < n:
        m = _SRT_TIME.search(lines[i])
        if not m:
            i += 1
            continue
        g = m.groups()
        start = _ms(*g[0:4])
        end = _ms(*g[4:8])
        i += 1
        body = []
        while i < n:
            line = lines[i]
            if _SRT_TIME.search(line):
                # timing line without blank separator; drop trailing index number
                if body and body[-1].strip().isdigit():
                    body.pop()
                break
            if not line.strip():
                # blank: end of cue unless next non-blank is not index/time
                j = i + 1
                while j < n and not lines[j].strip():
                    j += 1
                if j >= n:
                    i = j
                    break
                nxt = lines[j].strip()
                nxt2 = lines[j + 1] if j + 1 < n else ''
                if (nxt.isdigit() and _SRT_TIME.search(nxt2)) or _SRT_TIME.search(nxt):
                    i = j
                    break
                body.append('')
                i += 1
                continue
            body.append(line.rstrip())
            i += 1
        txt = '\n'.join(l for l in body).strip('\n')
        if txt.strip():
            cues.append(Cue(start, end, txt))
    return cues


def parse_vtt(text):
    cues = []
    blocks = re.split(r'\n\s*\n', text.replace('\r\n', '\n').replace('\r', '\n'))
    for block in blocks:
        lines = block.strip('\n').split('\n')
        for k, line in enumerate(lines):
            m = _VTT_SHORT.search(line)
            if m:
                g = m.groups()
                start = _ms(g[0] or 0, g[1], g[2], g[3])
                end = _ms(g[4] or 0, g[5], g[6], g[7])
                body = '\n'.join(lines[k + 1:]).strip()
                body = re.sub(r'</?c[^>]*>|</?v[^>]*>', '', body)
                body = html.unescape(body)          # &amp; &lt; &nbsp; ...
                if body:
                    cues.append(Cue(start, end, body))
                break
    return cues


_ASS_ITALIC_STYLE = re.compile(r'ital|thought|inner|flashback|narrat|internal', re.I)
_ASS_SIGN_STYLE = re.compile(r'sign|title|note|screen|caption|typeset', re.I)


def ass_text(style, body):
    """One ASS line as subtitle text: thoughts (italic tag or style) in <i>, signs and
    on-screen text (placed at the top, a sign style, \\pos) at the top with {\\an8};
    vector drawings (\\p1) dropped."""
    tags = ''.join(re.findall(r'\{([^}]*)\}', body))
    if re.search(r'\\p[1-9]', tags):
        return ''
    italic = bool(re.search(r'\\i1', tags)) or bool(_ASS_ITALIC_STYLE.search(style or ''))
    sign = bool(re.search(r'\\an[789]|\\pos\(|\\move\(', tags)) or bool(_ASS_SIGN_STYLE.search(style or ''))
    body = re.sub(r'\{[^}]*\}', '', body)
    body = body.replace('\\N', '\n').replace('\\n', '\n').replace('\\h', ' ').strip()
    body = '\n'.join(l.strip() for l in body.splitlines() if l.strip())
    if not body:
        return ''
    if italic:
        body = '<i>%s</i>' % body
    if sign:
        body = '{\\an8}' + body
    return body


def parse_ass(text):
    cues = []
    fmt = None
    for raw in text.replace('\r\n', '\n').split('\n'):
        line = raw.strip()
        if line.lower().startswith('format:') and fmt is None and 'start' in line.lower():
            fmt = [f.strip().lower() for f in line.split(':', 1)[1].split(',')]
            continue
        if not line.startswith('Dialogue:'):
            continue
        fields = fmt or ['layer', 'start', 'end', 'style', 'name', 'marginl',
                         'marginr', 'marginv', 'effect', 'text']
        parts = line.split(':', 1)[1].split(',', len(fields) - 1)
        if len(parts) < len(fields):
            continue
        rec = dict(zip(fields, parts))
        ms = _ASS_TIME.match(rec.get('start', '').strip())
        me = _ASS_TIME.match(rec.get('end', '').strip())
        if not ms or not me:
            continue
        s = _ms(ms.group(1), ms.group(2), ms.group(3), ms.group(4).ljust(2, '0') + '0')
        e = _ms(me.group(1), me.group(2), me.group(3), me.group(4).ljust(2, '0') + '0')
        body = ass_text(rec.get('style', ''), rec.get('text', ''))
        if body:
            cues.append(Cue(s, e, body))
    cues.sort(key=lambda c: c.start)
    return cues


def parse_microdvd(text, fps=23.976):
    cues = []
    lines = text.replace('\r\n', '\n').split('\n')
    for line in lines:
        m = _MICRODVD.match(line.strip())
        if not m:
            continue
        f1, f2, body = m.groups()
        if f1 == '1' and f2 == '1':
            try:
                fps = float(body.strip())
            except ValueError:
                pass
            continue
        start = int(int(f1) * 1000 / fps)
        end = int(int(f2) * 1000 / fps) if f2 else start + 2500
        body = re.sub(r'\{[^}]*\}', '', body).replace('|', '\n').strip()
        if body:
            cues.append(Cue(start, end, body))
    return cues


def parse(text, fps=23.976):
    fmt = detect_format(text)
    if fmt == 'vtt':
        cues = parse_vtt(text)
    elif fmt == 'ass':
        cues = parse_ass(text)
    elif fmt == 'microdvd':
        cues = parse_microdvd(text, fps or 23.976)
    else:
        cues = parse_srt(text)
    return cues


def _fmt(ms):
    ms = max(0, int(ms))
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms = divmod(rem, 1000)
    return '%02d:%02d:%02d,%03d' % (h, m, s, ms)


def to_srt(cues):
    out = []
    for idx, c in enumerate(cues, 1):
        out.append('%d\n%s --> %s\n%s\n' % (idx, _fmt(c.start), _fmt(c.end), c.text))
    return '\n'.join(out)


_SIGN = '{\\an8}'
_SMALL_OVERLAP = 500      # ms: less than this is sloppy timing → trimmed; more is meant


def _is_sign(c):
    return c.text.startswith(_SIGN)


def _italic(text):
    t = text.strip()
    return t.startswith('<i>') and t.endswith('</i>')


def _together(active):
    """The text of lines shown at the same time: the older one on top. Two or more spoken
    lines (not thoughts in italics) each get the dialogue dash."""
    spoken = [c for c in active if not _italic(c.text)]
    out = []
    for c in active:
        t = c.text.strip()
        if len(spoken) > 1 and c in spoken and not re.sub(r'^(<[^>]+>)*', '', t).startswith('-'):
            t = '- ' + t
        out.append(t)
    return '\n'.join(out)


def _split_overlaps(cues, gap_ms):
    """Lines meant to be on screen together (a thought and a spoken line, two speakers):
    cut the time into pieces — the first alone, both together (older on top), the second
    alone — so each keeps its whole time and none flashes by."""
    pts = sorted(set([c.start for c in cues] + [c.end for c in cues]))
    segs = []
    for t0, t1 in zip(pts, pts[1:]):
        if t1 - t0 < 1:
            continue
        active = [c for c in cues if c.start <= t0 and c.end >= t1]
        if not active:
            continue
        active = sorted(active, key=lambda c: (c.start, c.end))[:3]
        text = _together(active)
        if segs and segs[-1].text == text and t0 - segs[-1].end <= 1:
            segs[-1].end = t1
        else:
            segs.append(Cue(t0, t1, text))
    # a piece too short to read joins its neighbour
    out = []
    for c in segs:
        if out and c.end - c.start < 300 and c.start - out[-1].end <= 1:
            out[-1].end = c.end
            continue
        out.append(c)
    return out


def fix_timing(cues, min_ms=700, chars_per_sec=17.0, gap_ms=40):
    """Sort, drop broken cues, trim sloppy overlaps, keep real ones (shown together),
    give short cues reading time. Lines placed at the top ({\\an8}, signs) stay apart."""
    cues = [c for c in cues if c.text.strip()]
    for c in cues:
        if c.end < c.start:
            c.start, c.end = c.end, c.start
    cues.sort(key=lambda c: (c.start, c.end))
    # merge exact duplicates
    dedup = []
    for c in cues:
        if dedup and dedup[-1].text == c.text and c.start - dedup[-1].end < 200:
            dedup[-1].end = max(dedup[-1].end, c.end)
            continue
        dedup.append(c)
    signs = [c for c in dedup if _is_sign(c)]
    cues = [c for c in dedup if not _is_sign(c)]
    real = False
    for i, c in enumerate(cues):
        nxt = cues[i + 1].start if i + 1 < len(cues) else None
        if nxt is not None and c.end - nxt > _SMALL_OVERLAP and nxt - c.start >= 0:
            real = True                     # meant to be together: leave it whole
            continue
        plain = re.sub(r'<[^>]+>', '', c.text)
        want = max(min_ms, int(len(plain) / chars_per_sec * 1000))
        if c.end - c.start < want:
            c.end = c.start + want
        if nxt is not None and c.end > nxt - gap_ms:
            c.end = max(c.start + 300, nxt - gap_ms)
            if c.end > nxt:  # cues start too close; keep minimal overlap
                c.end = nxt
    if real:
        cues = _split_overlaps(cues, gap_ms)
    for c in signs:
        if c.end - c.start < min_ms:
            c.end = c.start + min_ms
    return sorted(cues + signs, key=lambda c: (c.start, c.end))