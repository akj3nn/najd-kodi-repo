# Rough preview of the Najd Skin Assistant window (not Kodi: just enough to check layout and text).
#
#     python3 tools/najd-skinassistant/preview.py <skin_dir> <skin_id> <section> <out.png> [focus=100|200]
#
# Runs the real controller against the given skin folder (with a fake Kodi) and draws the window XML.
import os
import re
import sys
import tempfile
import xml.etree.ElementTree as ET

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ADDON = os.path.join(ROOT, 'src', 'script.najd.skinassistant')
sys.path.insert(0, os.path.join(ADDON, 'tests'))
sys.path.insert(0, ADDON)
from fakekodi import FakeKodi, make_context  # noqa: E402

SKIN_DIR, SKIN_ID, SECTION, OUT = sys.argv[1:5]
FOCUS = int(sys.argv[5]) if len(sys.argv) > 5 else 200
MEDIA = os.path.join(ADDON, 'resources/skins/Default/media')
SIZES = {'font12': 26, 'font13': 30, 'font14': 33, 'font45': 46}
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
FONTB = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'

# ---------------- run the controller ----------------
prof = tempfile.mkdtemp()
fk = FakeKodi(SKIN_DIR, prof, SKIN_ID)
for a in ('script.skinvariables', 'script.texturemaker', 'plugin.video.themoviedb.helper', 'resource.font.robotocjksc',
          'resource.images.weathericons.white', 'resource.images.studios.coloured', 'resource.images.arctic.splash'):
    fk.addons[a] = {'version': '99'}
ctx = make_context(fk)
from resources.lib.ui.controller import SECTIONS, Controller  # noqa: E402
from resources.lib.diagnostics.engine import DiagnosticEngine  # noqa: E402
DiagnosticEngine(ctx).run()


class Host(object):
    def refresh(self):
        pass


c = Controller(ctx, None, Host(), ADDON)
c.goto(SECTION.split(':')[0])
if SECTION == 'customize:themes':        # a sub-page
    from resources.lib.ui.customize import ThemesView  # noqa: E402
    c.push(ThemesView(c))
rows = c.rows()
skin = ctx.skin
props = {'Najd.Skin': '%s %s  •  Kodi 21' % (skin.name, skin.version), 'Najd.Title': c.view.title,
         'Najd.Hint': c.view.hint}
sections = [{'label': t, 'icon': i, 'props': {}} for _k, t, i, _c in SECTIONS]
items = [{'label': r.label, 'label2': r.label2, 'icon': r.icon or 'g_info.png',
          'props': {'desc': r.desc, 'color': r.color or 'FFFFFFFF', 'kind': r.kind}} for r in rows]
first = next((i for i, it in enumerate(items) if it['props']['kind'] != 'header'), 0)
lists = {'100': (sections, c.section), '200': (items, first)}


# ---------------- tiny XML renderer ----------------
def info(text, item=None):
    def rep(m):
        key = m.group(1).split(',')[0]
        mm = re.match(r'Window\.Property\((.*)\)', key)
        if mm:
            return props.get(mm.group(1), '')
        mm = re.match(r'Container\((\d+)\)\.ListItem\.(.*)', key)
        if mm:
            lst, sel = lists[mm.group(1)]
            return field(lst[sel], mm.group(2)) if lst else ''
        if key.startswith('ListItem.') and item is not None:
            return field(item, key[9:])
        if key == 'System.Time':
            return '9:41 م'
        if key == 'System.Date':
            return 'الأحد، 29 نوفمبر 2026'
        return ''
    return re.sub(r'\$INFO\[([^\]]*)\]', rep, text or '')


def field(item, f):
    if f == 'Label':
        return item['label']
    if f == 'Label2':
        return item.get('label2', '')
    if f == 'Icon':
        return item['icon']
    if f.startswith('Property('):
        return item['props'].get(f[9:-1], '')
    return ''


def cond(c_, item=None):
    if not c_:
        return True
    c_ = c_.strip()
    if '|' in c_:
        return any(cond(x, item) for x in c_.split('|'))
    if c_.startswith('!'):
        return not cond(c_[1:], item)
    m = re.match(r'Control\.HasFocus\((\d+)\)', c_)
    if m:
        return int(m.group(1)) == FOCUS
    m = re.match(r'String\.IsEqual\((.*),(.*)\)$', c_)
    if m:
        return info('$INFO[%s]' % m.group(1), item) == m.group(2)
    return False


def color(v):
    v = (v or 'FFFFFFFF').strip()
    if not re.match(r'^[0-9A-Fa-f]{8}$', v):
        v = 'FFFFFFFF'
    return (int(v[2:4], 16), int(v[4:6], 16), int(v[6:8], 16), int(v[0:2], 16))


def num(el, tag, default=0):
    t = el.find(tag)
    return int(t.text) if t is not None else default


def draw_control(img, el, ox, oy, item=None):
    vis = el.find('visible')
    if vis is not None and not cond(vis.text, item):
        return
    t = el.get('type')
    x, y = ox + num(el, 'left'), oy + num(el, 'top')
    w, h = num(el, 'width', 1920), num(el, 'height', 1080)
    if t == 'group':
        for ch in el.findall('control'):
            draw_control(img, ch, x, y, item)
    elif t == 'image':
        tex = info(el.find('texture').text, item)
        p = os.path.join(MEDIA, tex)
        if not os.path.isfile(p):
            return
        src = Image.open(p).convert('RGBA')
        cd = el.find('colordiffuse')
        if src.size[0] <= 96 and tex in ('panel.png', 'pill.png'):
            r = min(24, h // 2, w // 2) if tex == 'panel.png' else min(w, h) // 2
            tile = Image.new('RGBA', (w * 2, h * 2), (0, 0, 0, 0))
            ImageDraw.Draw(tile).rounded_rectangle([0, 0, w * 2 - 1, h * 2 - 1], r * 2, fill=(255, 255, 255, 255))
            src = tile.resize((w, h), Image.LANCZOS)
        else:
            src = src.resize((w, h), Image.LANCZOS)
        if cd is not None:
            r_, g, b, a = color(info(cd.text, item))
            tint = Image.new('RGBA', src.size, (r_, g, b, 255))
            alpha = src.getchannel('A').point(lambda v: v * a // 255)
            tint.putalpha(alpha)
            src = tint
        img.alpha_composite(src, (x, y))
    elif t in ('label', 'textbox'):
        text = info(el.find('label').text, item)
        if not text:
            return
        bold = '[B]' in text
        text = re.sub(r'\[/?B\]', '', text).replace('[CR]', '\n')
        size = SIZES.get(el.findtext('font'), 28)
        font = ImageFont.truetype(FONTB if bold else FONT, size)
        col = color(info(el.findtext('textcolor'), item))
        layer = Image.new('RGBA', img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        align = el.findtext('align') or 'left'
        lines = text.split('\n') if t == 'textbox' else [text.split('\n')[0]]
        yy = y + ((h - size) // 2 - 4 if t == 'label' and el.findtext('aligny') == 'center' else 0)
        for line in lines:
            while d.textlength(line, font=font) > w and len(line) > 4:
                line = line[:-2]
            tw = d.textlength(line, font=font)
            xx = x + (w - tw if align == 'right' else (w - tw) / 2 if align == 'center' else 0)
            d.text((xx, yy), line, font=font, fill=col, direction='rtl' if re.search('[؀-ۿ]', line) else None)
            yy += int(size * 1.35)
            if yy > y + h - size:
                break
        img.alpha_composite(layer)
    elif t == 'list':
        lst, sel = lists[el.get('id')]
        top, ystep = 0, 0
        for i, it in enumerate(lst):
            layouts = el.findall('focusedlayout' if i == sel else 'itemlayout')
            lay = next((l for l in layouts if l.get('condition') and cond(l.get('condition'), it)), None)
            if lay is None:
                lay = next(l for l in layouts if not l.get('condition'))
            ystep = int(lay.get('height'))
            if top + ystep > h:
                break
            for ch in lay.findall('control'):
                draw_control(img, ch, x, y + top, it)
            top += ystep


root = ET.parse(os.path.join(ADDON, 'resources/skins/Default/1080i/najd-skinassistant.xml')).getroot()
canvas = Image.new('RGBA', (1920, 1080), (0, 0, 0, 255))
for ctl in root.find('controls').findall('control'):
    draw_control(canvas, ctl, 0, 0)
canvas.convert('RGB').resize((1280, 720), Image.LANCZOS).save(OUT)
print('wrote', OUT, len(rows), 'rows')
