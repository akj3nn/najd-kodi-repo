# Very rough Kodi-skin preview: renders najd-stats.xml with the state from harness.py.
import json, os, re, sys
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw, ImageFont

ADDON, STATE, TAB, FOCUS, OUT = sys.argv[1:6]
MEDIA = os.path.join(ADDON, 'resources/skins/Default/media')
st = json.load(open(STATE))
props = dict(st['props'])
props['NajdStats.Tab'] = TAB
lists = st['lists']
ctlstate = st['ctls']
FOCUS = int(FOCUS)
FONTS = {'font13': 27, 'font14': 31, 'font45': 62}
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
FONTB = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'


def info(text, item=None):
    def rep(m):
        expr = m.group(1)
        parts = expr.split(',', 1)
        key = parts[0]
        pre = parts[1] if len(parts) > 1 else ''
        v = ''
        mm = re.match(r'Window\.Property\((.*)\)', key)
        if mm:
            v = props.get(mm.group(1), '')
        mm = re.match(r'Container\((\d+)\)\.(ListItem\..*)', key)
        if mm:
            it = (lists.get(mm.group(1)) or [None])[0]
            return rep(re.match(r'(.*)', mm.group(2))) if False else info('$INFO[%s]' % mm.group(2), it)
        if key.startswith('ListItem.') and item is not None:
            f = key[9:]
            if f == 'Label': v = item['label']
            elif f == 'Label2': v = item['label2']
            elif f.startswith('Property('): v = item['props'].get(f[9:-1], '')
            elif f.startswith('Art('): v = item['art'].get(f[4:-1], '')
        if key == 'System.Date':
            v = 'الأحد، 29 نوفمبر 2026'
        return (pre + v) if v else ''
    return re.sub(r'\$INFO\[([^\]]*)\]', rep, text or '')


def cond(c, item=None):
    if c is None:
        return True
    c = c.strip()
    if c == 'true': return True
    if c == 'false': return False
    def atom(a):
        a = a.strip()
        neg = a.startswith('!')
        a = a.lstrip('!')
        r = False
        m = re.match(r'String\.IsEqual\((.*),(.*)\)$', a)
        if m:
            r = info('$INFO[%s]' % m.group(1), item) == m.group(2)
        m = re.match(r'String\.IsEmpty\((.*)\)$', a)
        if m:
            r = info('$INFO[%s]' % m.group(1), item) == ''
        m = re.match(r'Control\.HasFocus\((\d+)\)$', a)
        if m:
            r = int(m.group(1)) == FOCUS
        m = re.match(r'Integer\.IsGreater\(Container\((\d+)\)\.NumItems,(\d+)\)$', a)
        if m:
            r = len(lists.get(m.group(1), [])) > int(m.group(2))
        return (not r) if neg else r
    return all(atom(p) for p in c.split('+'))


_cache = {}


def tex(name):
    p = os.path.join(MEDIA, name)
    if not name or not os.path.exists(p):
        return None
    if p not in _cache:
        _cache[p] = Image.open(p).convert('RGBA')
    return _cache[p]


def diffuse(img, hexcol):
    if not hexcol:
        return img
    a, r, g, b = (int(hexcol[i:i + 2], 16) for i in (0, 2, 4, 6))
    px = img.copy()
    R, G, B, A = px.split()
    R = R.point(lambda v: v * r // 255); G = G.point(lambda v: v * g // 255)
    B = B.point(lambda v: v * b // 255); A = A.point(lambda v: v * a // 255)
    return Image.merge('RGBA', (R, G, B, A))


def nine(img, w, h, b):
    if not b:
        return img.resize((max(1, w), max(1, h)))
    W, H = img.size
    b = min(b, W // 2, H // 2, w // 2, h // 2)
    out = Image.new('RGBA', (w, h))
    xs = [(0, b, 0, b), (b, W - b, b, w - b), (W - b, W, w - b, w)]
    ys = [(0, b, 0, b), (b, H - b, b, h - b), (H - b, H, h - b, h)]
    for sx0, sx1, dx0, dx1 in xs:
        for sy0, sy1, dy0, dy1 in ys:
            if dx1 > dx0 and dy1 > dy0 and sx1 > sx0 and sy1 > sy0:
                out.paste(img.crop((sx0, sy0, sx1, sy1)).resize((dx1 - dx0, dy1 - dy0)), (dx0, dy0))
    return out


def num(el, tag, d=0):
    e = el.find(tag)
    return int(e.text) if e is not None and e.text else d


def draw_image(canvas, el, ox, oy, item=None, cid=None):
    x, y, w, h = num(el, 'left') + ox, num(el, 'top') + oy, num(el, 'width'), num(el, 'height')
    if cid and str(cid) in ctlstate:
        cx, cy, ch, vis = ctlstate[str(cid)]
        if not vis: return
        x, y, h = cx, cy, ch
    t = el.find('texture')
    name = info(t.text, item)
    img = tex(name)
    if img is None and t.get('fallback'):
        img = tex(t.get('fallback'))
    if img is None or w <= 0 or h <= 0:
        return
    col = el.findtext('colordiffuse') or t.get('colordiffuse')
    img = nine(img, w, h, int(t.get('border') or 0))
    if t.get('diffuse'):
        m = tex(t.get('diffuse')).resize((w, h)).split()[3]
        a = img.split()[3]
        img.putalpha(Image.composite(a, Image.new('L', (w, h), 0), m))
    canvas.alpha_composite(diffuse(img, col), (x, y))


def draw_text(canvas, text, x, y, w, h, font, color, align, aligny='center', wrap=False, item=None):
    text = info(text, item)
    bold = '[B]' in text
    text = re.sub(r'\[/?B\]', '', text)
    if not text:
        return
    f = ImageFont.truetype(FONTB if bold else FONT, FONTS.get(font, 27))
    a, r, g, b = (int(color[i:i + 2], 16) for i in (0, 2, 4, 6))
    d = ImageDraw.Draw(canvas)
    lines = text.replace('[CR]', '\n').split('\n')
    if not wrap:
        lines = lines[:1]
    else:
        out = []
        for ln in lines:
            cur = ''
            for wd in ln.split(' '):
                t = (cur + ' ' + wd).strip()
                if d.textlength(t, font=f) > w and cur:
                    out.append(cur); cur = wd
                else:
                    cur = t
            out.append(cur)
        lines = out
    lh = FONTS.get(font, 27) * 1.35
    ty = y + (h - lh * len(lines)) / 2 if aligny == 'center' and not wrap else y
    for ln in lines:
        tw = d.textlength(ln, font=f)
        while tw > w and len(ln) > 2:
            ln = ln[:-2] + '…'; tw = d.textlength(ln, font=f)
        tx = x if align == 'left' else (x + w - tw if align == 'right' else x + (w - tw) / 2)
        d.text((tx, ty), ln, font=f, fill=(r, g, b, a))
        ty += lh
        if ty > y + h: break


def draw_label(canvas, el, ox, oy, item=None):
    x0, y0 = num(el, 'left') + ox, num(el, 'top') + oy
    if el.get('id') and el.get('id') in ctlstate:
        x0, y0 = ctlstate[el.get('id')][0], ctlstate[el.get('id')][1]
    draw_text(canvas, el.findtext('label'), x0, y0, num(el, 'width'),
              num(el, 'height'), el.findtext('font'), el.findtext('textcolor') or 'FFFFFFFF',
              el.findtext('align') or 'left', wrap=False, item=item)


def render(canvas, controls, ox=0, oy=0, item=None):
    for el in controls:
        if el.tag != 'control':
            continue
        if not cond(el.findtext('visible'), item):
            continue
        t = el.get('type')
        cid = int(el.get('id')) if el.get('id') else None
        if t == 'group':
            render(canvas, list(el), ox + num(el, 'left'), oy + num(el, 'top'), item)
        elif t == 'image':
            draw_image(canvas, el, ox, oy, item, cid)
        elif t == 'label':
            draw_label(canvas, el, ox, oy, item)
        elif t == 'textbox':
            draw_text(canvas, el.findtext('label'), num(el, 'left') + ox, num(el, 'top') + oy, num(el, 'width'),
                      num(el, 'height'), el.findtext('font'), el.findtext('textcolor'), el.findtext('align') or 'left',
                      wrap=True)
        elif t == 'button':
            x, y, w, h = num(el, 'left') + ox, num(el, 'top') + oy, num(el, 'width'), num(el, 'height')
            k = 'texturefocus' if cid == FOCUS else 'texturenofocus'
            te = el.find(k)
            img = nine(tex(te.text), w, h, int(te.get('border') or 0))
            canvas.alpha_composite(diffuse(img, te.get('colordiffuse')), (x, y))
            col = el.findtext('focusedcolor') if cid == FOCUS else el.findtext('textcolor')
            off = num(el, 'textoffsetx')
            draw_text(canvas, el.findtext('label'), x + off, y, w - 2 * off, h, el.findtext('font'), col,
                      el.findtext('align') or 'left')
        elif t == 'list':
            x, y, w, h = num(el, 'left') + ox, num(el, 'top') + oy, num(el, 'width'), num(el, 'height')
            items = lists.get(str(cid), [])
            il, fl = el.find('itemlayout'), el.find('focusedlayout')
            ih = int(il.get('height'))
            for n, it in enumerate(items):
                if (n + 1) * ih > h: break
                lay = fl if (n == 0 and FOCUS == cid) else il
                render(canvas, list(lay), x, y + n * ih, it)


root = ET.parse(os.path.join(ADDON, 'resources/skins/Default/1080i/najd-stats.xml')).getroot()
canvas = Image.new('RGBA', (1920, 1080), (0, 0, 0, 255))
render(canvas, list(root.find('controls')))
canvas.convert('RGB').save(OUT, quality=85)
print('rendered', OUT)
