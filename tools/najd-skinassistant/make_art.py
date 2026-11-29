# Generates the artwork of script.najd.skinassistant (output goes into the add-on).
#     python3 tools/najd-skinassistant/make_art.py src/script.najd.skinassistant
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFilter

ADDON = sys.argv[1]
MEDIA = os.path.join(ADDON, 'resources', 'skins', 'Default', 'media')
os.makedirs(MEDIA, exist_ok=True)
SS = 4
NAVY_TOP, NAVY_BOT = (22, 52, 99), (10, 22, 46)
GOLD, GOLD_D = (233, 185, 73), (196, 142, 40)
WHITE = (255, 255, 255)


def vgrad(w, h, top, bot):
    img = Image.new('RGB', (w, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / max(1, h - 1)
        d.line([(0, y), (w, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(top, bot)))
    return img


def save(img, name):
    img.save(os.path.join(MEDIA, name) if '/' not in name else name, optimize=True)


def brush(size):
    img = Image.new('RGBA', (size * SS, size * SS), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img), SS * size / 64.0


def done(img, size):
    return img.resize((size, size), Image.LANCZOS)


# ---------------- glyphs (white on transparent, tinted in XML) ----------------
def glyph(name, size=64):
    img, d, u = brush(size)
    W = WHITE + (255,)
    lw = int(5 * u)

    def P(*pts):
        return [(x * u, y * u) for x, y in pts]

    def circle(cx, cy, r, width=None, fill=None):
        d.ellipse([(cx - r) * u, (cy - r) * u, (cx + r) * u, (cy + r) * u], outline=None if fill else W,
                  width=width or lw, fill=fill)

    if name == 'home':
        d.polygon(P((32, 8), (58, 30), (50, 30), (50, 56), (14, 56), (14, 30), (6, 30)), fill=W)
        d.rectangle(P((27, 38), (37, 56)), fill=(0, 0, 0, 0))
    elif name in ('search', 'zoom'):
        circle(27, 27, 17)
        d.line(P((39, 39), (56, 56)), fill=W, width=int(8 * u))
        if name == 'zoom':
            d.line(P((19, 27), (35, 27)), fill=W, width=lw)
            d.line(P((27, 19), (27, 35)), fill=W, width=lw)
    elif name == 'wrench':
        d.line(P((14, 50), (40, 24)), fill=W, width=int(10 * u))
        circle(44, 20, 13, width=int(7 * u))
        d.polygon(P((44, 4), (60, 20), (52, 26), (38, 12)), fill=(0, 0, 0, 0))
    elif name == 'menu':
        for y in (16, 32, 48):
            d.rounded_rectangle(P((10, y - 4), (54, y + 4)), 4 * u, fill=W)
    elif name == 'widget':
        for x, y in ((8, 8), (36, 8), (8, 36), (36, 36)):
            d.rounded_rectangle(P((x, y), (x + 20, y + 20)), 4 * u, fill=W)
    elif name == 'link':
        d.rounded_rectangle(P((6, 22), (36, 42)), 10 * u, outline=W, width=lw)
        d.rounded_rectangle(P((28, 22), (58, 42)), 10 * u, outline=W, width=lw)
    elif name == 'magic':
        pts = []
        for k in range(10):
            r = 26 if k % 2 == 0 else 11
            a = -math.pi / 2 + k * math.pi / 5
            pts.append((32 + r * math.cos(a), 34 + r * math.sin(a)))
        d.polygon(P(*pts), fill=W)
    elif name == 'backup':
        d.rounded_rectangle(P((8, 14), (56, 54)), 6 * u, outline=W, width=lw)
        d.line(P((8, 26), (56, 26)), fill=W, width=lw)
        d.rectangle(P((26, 34), (38, 40)), fill=W)
    elif name == 'log':
        d.rounded_rectangle(P((12, 6), (52, 58)), 6 * u, outline=W, width=lw)
        for y in (20, 31, 42):
            d.line(P((20, y), (44, y)), fill=W, width=int(4 * u))
    elif name == 'settings':
        for k in range(8):
            a = k * math.pi / 4
            d.line(P((32 + 14 * math.cos(a), 32 + 14 * math.sin(a)), (32 + 26 * math.cos(a), 32 + 26 * math.sin(a))),
                   fill=W, width=int(9 * u))
        circle(32, 32, 17, fill=W)
        circle(32, 32, 7, fill=(0, 0, 0, 0))
    elif name == 'play':
        d.polygon(P((50, 10), (50, 54), (14, 32)), fill=W)       # pointing left (RTL "go")
    elif name == 'info':
        circle(32, 32, 25)
        d.rectangle(P((29, 28), (35, 46)), fill=W)
        circle(32, 19, 4, fill=W)
    elif name == 'check':
        d.line(P((10, 34), (26, 50), (54, 16)), fill=W, width=int(8 * u), joint='curve')
    elif name == 'eye':
        d.ellipse(P((4, 16), (60, 48)), outline=W, width=lw)
        circle(32, 32, 9, fill=W)
    elif name == 'undo':
        d.arc([14 * u, 14 * u, 54 * u, 54 * u], 200, 90, fill=W, width=lw)
        d.polygon(P((6, 22), (24, 14), (22, 32)), fill=W)
    elif name == 'refresh':
        d.arc([10 * u, 10 * u, 54 * u, 54 * u], 30, 320, fill=W, width=lw)
        d.polygon(P((44, 4), (58, 18), (42, 22)), fill=W)
    elif name == 'plus':
        d.rounded_rectangle(P((28, 8), (36, 56)), 3 * u, fill=W)
        d.rounded_rectangle(P((8, 28), (56, 36)), 3 * u, fill=W)
    elif name == 'sort':
        for i, w in enumerate((44, 32, 20)):
            y = 16 + i * 16
            d.rounded_rectangle(P((54 - w, y - 4), (54, y + 4)), 3 * u, fill=W)
    elif name == 'toggle':
        d.rounded_rectangle(P((4, 18), (60, 46)), 14 * u, outline=W, width=lw)
        circle(44, 32, 9, fill=W)
    elif name == 'save':
        d.rounded_rectangle(P((8, 8), (56, 56)), 6 * u, outline=W, width=lw)
        d.rectangle(P((18, 8), (44, 22)), fill=W)
        d.rectangle(P((18, 34), (46, 50)), outline=W, width=int(4 * u))
    elif name == 'layout':
        d.rounded_rectangle(P((6, 8), (58, 56)), 6 * u, outline=W, width=lw)
        d.line(P((24, 8), (24, 56)), fill=W, width=lw)
        d.line(P((24, 30), (58, 30)), fill=W, width=lw)
    elif name == 'alert':
        d.polygon(P((32, 6), (60, 56), (4, 56)), fill=W)
        d.rectangle(P((29, 22), (35, 40)), fill=(0, 0, 0, 0))
        d.rectangle(P((29, 45), (35, 51)), fill=(0, 0, 0, 0))
    return done(img, size)


GLYPHS = ('home', 'search', 'zoom', 'wrench', 'menu', 'widget', 'link', 'magic', 'backup', 'log', 'settings',
          'play', 'info', 'check', 'eye', 'undo', 'refresh', 'plus', 'sort', 'toggle', 'save', 'layout', 'alert')


def icon(size=512):
    S = size * SS
    bg = vgrad(S, S, NAVY_TOP, NAVY_BOT).convert('RGBA')
    # gold ring + palette/brush mark: "skin assistant"
    glow = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([S * .14, S * .14, S * .86, S * .86], fill=GOLD + (70,))
    glow = glow.filter(ImageFilter.GaussianBlur(S * .05))
    bg.alpha_composite(glow)
    d = ImageDraw.Draw(bg)
    d.ellipse([S * .17, S * .17, S * .83, S * .83], outline=GOLD + (255,), width=int(S * .035))
    # 2x2 widget grid
    cell, gap, x0, y0 = S * .15, S * .04, S * .325, S * .325
    for i in range(2):
        for j in range(2):
            x, y = x0 + i * (cell + gap), y0 + j * (cell + gap)
            col = GOLD if (i, j) == (1, 0) else WHITE
            d.rounded_rectangle([x, y, x + cell, y + cell], S * .03, fill=col + (255,))
    mask = Image.new('L', (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, S - 1, S - 1], S * .2, fill=255)
    out = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    out.paste(bg, (0, 0), mask)
    return out.resize((size, size), Image.LANCZOS)


def background(w=1920, h=1080):
    img = vgrad(w, h, (16, 36, 70), (7, 14, 30)).convert('RGBA')
    glow = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([w * .55, -h * .4, w * 1.3, h * .6], fill=(60, 110, 190, 60))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(160)))
    return img.convert('RGB')


def rounded(w, h, r, name):
    img = Image.new('RGBA', (w * SS, h * SS), (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle([0, 0, w * SS - 1, h * SS - 1], r * SS, fill=(255, 255, 255, 255))
    save(img.resize((w, h), Image.LANCZOS), name)


if __name__ == '__main__':
    save(icon(512), os.path.join(ADDON, 'icon.png'))
    bgimg = background()
    bgimg.save(os.path.join(ADDON, 'fanart.jpg'), quality=88)
    bgimg.save(os.path.join(MEDIA, 'bg.jpg'), quality=88)
    save(icon(160), 'logo.png')
    Image.new('RGBA', (8, 8), (255, 255, 255, 255)).save(os.path.join(MEDIA, 'white.png'))
    rounded(96, 96, 24, 'panel.png')
    rounded(64, 64, 32, 'pill.png')
    rounded(32, 32, 16, 'dot.png')
    for g in GLYPHS:
        save(glyph(g), 'g_%s.png' % g)
    print('ok', len(GLYPHS), 'glyphs')
