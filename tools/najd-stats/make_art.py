# Generates the artwork of script.najd.stats (run once; output goes into the add-on).
import math, os, sys
from PIL import Image, ImageDraw, ImageFilter

ADDON = sys.argv[1]
MEDIA = os.path.join(ADDON, 'resources', 'skins', 'Default', 'media')
os.makedirs(MEDIA, exist_ok=True)
SS = 4  # supersampling

NAVY_TOP, NAVY_BOT = (22, 52, 99), (10, 22, 46)
GOLD, GOLD_D = (233, 185, 73), (196, 142, 40)
SKY, SKY_D = (120, 180, 235), (64, 128, 200)
WHITE = (255, 255, 255)


def vgrad(w, h, top, bot):
    img = Image.new('RGB', (w, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / max(1, h - 1)
        d.line([(0, y), (w, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(top, bot)))
    return img


def rounded_mask(w, h, r):
    m = Image.new('L', (w * SS, h * SS), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w * SS - 1, h * SS - 1], r * SS, fill=255)
    return m.resize((w, h), Image.LANCZOS)


def save(img, name):
    img.save(os.path.join(MEDIA, name) if not name.startswith('/') else name, optimize=True)


# ---------------- icon ----------------
def icon(size=512):
    S = size * SS
    bg = vgrad(S, S, NAVY_TOP, NAVY_BOT).convert('RGBA')
    d = ImageDraw.Draw(bg)
    u = S / 512.0
    # bars
    bars = [(118, 300, SKY_D, SKY), (196, 236, SKY_D, SKY), (274, 186, GOLD_D, GOLD), (352, 120, GOLD_D, GOLD)]
    base = 404
    for x, top, dark, light in bars:
        x0, x1 = x * u, (x + 62) * u
        d.rounded_rectangle([x0, top * u, x1, base * u], 14 * u, fill=light)
        d.rounded_rectangle([x0 + 36 * u, top * u, x1, base * u], 14 * u, fill=dark)
        d.rectangle([x0 + 36 * u, top * u + 14 * u, x0 + 46 * u, base * u], fill=dark)
    # baseline
    d.rounded_rectangle([96 * u, 412 * u, 436 * u, 426 * u], 7 * u, fill=(220, 230, 245))
    # trend line with dots
    pts = [(149, 262), (227, 200), (305, 150), (383, 86)]
    d.line([(x * u, y * u) for x, y in pts], fill=WHITE, width=int(10 * u), joint='curve')
    for x, y in pts:
        r = 15 * u
        d.ellipse([x * u - r, y * u - r, x * u + r, y * u + r], fill=WHITE)
        r = 7 * u
        d.ellipse([x * u - r, y * u - r, x * u + r, y * u + r], fill=GOLD_D)
    # play badge
    cx, cy, r = 136 * u, 128 * u, 54 * u
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=GOLD)
    d.polygon([(cx - 16 * u, cy - 26 * u), (cx - 16 * u, cy + 26 * u), (cx + 28 * u, cy)], fill=NAVY_BOT)
    out = bg.resize((size, size), Image.LANCZOS)
    out.putalpha(rounded_mask(size, size, int(size * 0.18)))
    return out


ic = icon(512)
ic.save(os.path.join(ADDON, 'icon.png'), optimize=True)
icon(256).save(os.path.join(MEDIA, 'logo.png'), optimize=True)

# ---------------- background / fanart ----------------
def background(w=1920, h=1080):
    img = vgrad(w, h, (16, 30, 58), (6, 12, 26)).convert('RGBA')
    glow = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    g = ImageDraw.Draw(glow)
    g.ellipse([1300, -500, 2400, 500], fill=(70, 120, 210, 70))
    g.ellipse([-500, 650, 600, 1500], fill=(233, 185, 73, 28))
    glow = glow.filter(ImageFilter.GaussianBlur(160))
    img = Image.alpha_composite(img, glow)
    # faint dotted grid
    dots = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    dd = ImageDraw.Draw(dots)
    for y in range(20, h, 48):
        for x in range(20, w, 48):
            dd.ellipse([x - 1.2, y - 1.2, x + 1.2, y + 1.2], fill=(255, 255, 255, 10))
    return Image.alpha_composite(img, dots).convert('RGB')


bg = background()
bg.save(os.path.join(MEDIA, 'bg.jpg'), quality=88)
bg.save(os.path.join(ADDON, 'fanart.jpg'), quality=85)

# ---------------- UI pieces (white, tinted in the skin with colordiffuse) ----------------
def rrect(w, h, r, name, outline=0):
    m = Image.new('L', (w * SS, h * SS), 0)
    dm = ImageDraw.Draw(m)
    if outline:
        dm.rounded_rectangle([0, 0, w * SS - 1, h * SS - 1], r * SS, fill=255)
        dm.rounded_rectangle([outline * SS, outline * SS, w * SS - 1 - outline * SS, h * SS - 1 - outline * SS],
                             (r - outline) * SS, fill=0)
    else:
        dm.rounded_rectangle([0, 0, w * SS - 1, h * SS - 1], r * SS, fill=255)
    a = m.resize((w, h), Image.LANCZOS)
    img = Image.new('RGBA', (w, h), (255, 255, 255, 0))
    img.putalpha(a)
    save(img, name)


rrect(64, 64, 22, 'panel.png')            # border="24"
rrect(64, 64, 22, 'panel_line.png', 3)    # border="24"
rrect(40, 40, 12, 'pill.png')             # border="14"
rrect(52, 64, 10, 'bar.png')              # border="12" (chart bars)
rrect(24, 24, 6, 'line.png')              # border="8"
Image.new('RGBA', (8, 8), (255, 255, 255, 255)).save(os.path.join(MEDIA, 'white.png'))

# circle and avatar placeholder
def circle(size, name, ring=0):
    m = Image.new('L', (size * SS, size * SS), 0)
    dm = ImageDraw.Draw(m)
    dm.ellipse([0, 0, size * SS - 1, size * SS - 1], fill=255)
    if ring:
        dm.ellipse([ring * SS, ring * SS, (size - ring) * SS - 1, (size - ring) * SS - 1], fill=0)
    img = Image.new('RGBA', (size, size), (255, 255, 255, 0))
    img.putalpha(m.resize((size, size), Image.LANCZOS))
    save(img, name)


circle(256, 'circle.png')
circle(256, 'ring.png', 8)

# round mask frame for actor photos: opaque outside the circle in background-ish colour is not
# portable, so photos are drawn with Kodi's diffuse mask instead (mask.png: white circle)
def avatar(size=256):
    S = size * SS
    img = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([0, 0, S - 1, S - 1], fill=(40, 62, 100, 255))
    d.ellipse([S * 0.34, S * 0.2, S * 0.66, S * 0.52], fill=(140, 165, 205, 255))
    d.pieslice([S * 0.18, S * 0.56, S * 0.82, S * 1.2], 180, 360, fill=(140, 165, 205, 255))
    m = Image.new('L', (S, S), 0)
    ImageDraw.Draw(m).ellipse([0, 0, S - 1, S - 1], fill=255)
    img.putalpha(Image.composite(img.split()[3], Image.new('L', (S, S), 0), m))
    save(img.resize((size, size), Image.LANCZOS), 'avatar.png')


avatar()

def poster(w=200, h=300):
    S = SS
    img = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, w * S - 1, h * S - 1], 14 * S, fill=(34, 52, 86, 255))
    cx, cy = w * S / 2, h * S / 2
    r = 46 * S
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(70, 98, 145, 255))
    d.polygon([(cx - 14 * S, cy - 24 * S), (cx - 14 * S, cy + 24 * S), (cx + 26 * S, cy)], fill=(34, 52, 86, 255))
    save(img.resize((w, h), Image.LANCZOS), 'poster.png')


poster()

# progress bars step 00..20 for list items (track + fill)
for step in range(21):
    w, h = 360, 12
    img = Image.new('RGBA', (w * SS, h * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, w * SS - 1, h * SS - 1], h * SS / 2, fill=(255, 255, 255, 40))
    fw = int(w * SS * step / 20.0)
    if fw > 0:
        fw = max(fw, h * SS)
        # fill grows from the right (RTL)
        d.rounded_rectangle([w * SS - fw, 0, w * SS - 1, h * SS - 1], h * SS / 2, fill=(255, 255, 255, 255))
    save(img.resize((w, h), Image.LANCZOS), 'prog_%02d.png' % step)

# ---------------- badges ----------------
TIER_COL = {
    'bronze': ((214, 140, 84), (150, 86, 44)),
    'silver': ((222, 230, 240), (140, 154, 175)),
    'gold': ((250, 208, 98), (196, 142, 40)),
    'diamond': ((140, 225, 250), (60, 140, 210)),
    'locked': ((70, 84, 110), (44, 54, 76)),
}


def badge(tier, size=200):
    S = size * SS
    light, dark = TIER_COL[tier]
    img = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = S / 2
    # 12-point rosette
    pts = []
    for i in range(24):
        a = math.pi * 2 * i / 24 - math.pi / 2
        r = (S * 0.49) if i % 2 == 0 else (S * 0.43)
        pts.append((c + r * math.cos(a), c + r * math.sin(a)))
    d.polygon(pts, fill=dark)
    r = S * 0.40
    d.ellipse([c - r, c - r, c + r, c + r], fill=light)
    r = S * 0.33
    d.ellipse([c - r, c - r, c + r, c + r], fill=dark)
    # soft highlight
    hl = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(hl).ellipse([c - S * 0.3, c - S * 0.32, c + S * 0.2, c - S * 0.02], fill=(255, 255, 255, 40))
    img = Image.alpha_composite(img, hl.filter(ImageFilter.GaussianBlur(S * 0.03)))
    save(img.resize((size, size), Image.LANCZOS), 'badge_%s.png' % tier)


for t in TIER_COL:
    badge(t)


# glyphs (white, drawn on top of badges and cards)
def glyph(name, draw_fn, size=128):
    S = size * SS
    img = Image.new('RGBA', (S, S), (255, 255, 255, 0))
    m = Image.new('L', (S, S), 0)
    draw_fn(ImageDraw.Draw(m), S)
    img.putalpha(m)
    save(img.resize((size, size), Image.LANCZOS), 'g_%s.png' % name)


def g_film(d, S):
    d.rounded_rectangle([S * .16, S * .22, S * .84, S * .78], S * .06, fill=255)
    for i in range(5):
        x = S * (.22 + i * .125)
        d.rectangle([x, S * .26, x + S * .06, S * .32], fill=0)
        d.rectangle([x, S * .68, x + S * .06, S * .74], fill=0)
    d.rectangle([S * .22, S * .37, S * .78, S * .63], fill=0)
    d.rectangle([S * .26, S * .40, S * .48, S * .60], fill=255)
    d.rectangle([S * .52, S * .40, S * .74, S * .60], fill=255)


def g_clock(d, S):
    c = S / 2
    d.ellipse([S * .14, S * .14, S * .86, S * .86], fill=255)
    d.ellipse([S * .22, S * .22, S * .78, S * .78], fill=0)
    d.line([(c, c), (c, S * .3)], fill=255, width=int(S * .07))
    d.line([(c, c), (S * .66, S * .6)], fill=255, width=int(S * .07))
    d.ellipse([c - S * .05, c - S * .05, c + S * .05, c + S * .05], fill=255)


def g_tv(d, S):
    d.rounded_rectangle([S * .12, S * .2, S * .88, S * .72], S * .07, fill=255)
    d.rounded_rectangle([S * .19, S * .27, S * .81, S * .65], S * .03, fill=0)
    d.rounded_rectangle([S * .32, S * .78, S * .68, S * .85], S * .03, fill=255)
    d.polygon([(S * .43, S * .38), (S * .43, S * .56), (S * .6, S * .47)], fill=255)


def g_check(d, S):
    d.ellipse([S * .12, S * .12, S * .88, S * .88], fill=255)
    d.line([(S * .3, S * .52), (S * .45, S * .66), (S * .72, S * .37)], fill=0, width=int(S * .09), joint='curve')


def g_flame(d, S):
    def drop(cx, cy, w, h, lean):
        pts = []
        for i in range(90):
            t = i / 89.0 * 2 * math.pi
            x = math.sin(t) * (1 - math.cos(t)) * 0.5
            y = -math.cos(t)
            # lean the tip sideways so it reads as a flame, not a drop
            x += lean * max(0.0, -y) ** 2
            pts.append((S * (cx + w * x), S * (cy + h * y)))
        return pts
    d.polygon(drop(.5, .54, .42, .36, .25), fill=255)
    d.polygon(drop(.3, .66, .16, .2, -.3), fill=255)
    d.polygon(drop(.52, .7, .2, .17, .15), fill=0)


def g_calendar(d, S):
    d.rounded_rectangle([S * .16, S * .2, S * .84, S * .84], S * .07, fill=255)
    d.rectangle([S * .22, S * .36, S * .78, S * .78], fill=0)
    d.rounded_rectangle([S * .3, S * .12, S * .37, S * .28], S * .03, fill=255)
    d.rounded_rectangle([S * .63, S * .12, S * .7, S * .28], S * .03, fill=255)
    for r in range(3):
        for c in range(4):
            x, y = S * (.27 + c * .13), S * (.42 + r * .12)
            d.rectangle([x, y, x + S * .08, y + S * .07], fill=255)


def g_popcorn(d, S):
    for x, y in ((.36, .3), (.5, .24), (.64, .3), (.43, .36), (.57, .36)):
        r = S * .1
        d.ellipse([S * x - r, S * y - r, S * x + r, S * y + r], fill=255)
    d.polygon([(S * .24, S * .4), (S * .76, S * .4), (S * .68, S * .88), (S * .32, S * .88)], fill=255)
    for x in (.4, .5, .6):
        d.line([(S * x, S * .46), (S * (x + (x - .5) * .3), S * .84)], fill=0, width=int(S * .035))


def g_moon(d, S):
    d.ellipse([S * .14, S * .14, S * .82, S * .82], fill=255)
    d.ellipse([S * .34, S * .06, S * .96, S * .68], fill=0)
    for x, y, r in ((.74, .36, .05), (.6, .2, .032)):
        d.ellipse([S * (x - r), S * (y - r), S * (x + r), S * (y + r)], fill=255)


def g_mask(d, S):
    # palette (variety of genres)
    d.ellipse([S * .12, S * .16, S * .88, S * .84], fill=255)
    d.ellipse([S * .56, S * .52, S * .78, S * .74], fill=0)
    for x, y in ((.32, .36), (.5, .28), (.68, .38), (.3, .58)):
        r = S * .065
        d.ellipse([S * x - r, S * y - r, S * x + r, S * y + r], fill=0)


def g_reel(d, S):
    c = S / 2
    d.ellipse([S * .12, S * .12, S * .88, S * .88], fill=255)
    for i in range(5):
        a = 2 * math.pi * i / 5 - math.pi / 2
        x, y = c + S * .22 * math.cos(a), c + S * .22 * math.sin(a)
        r = S * .085
        d.ellipse([x - r, y - r, x + r, y + r], fill=0)
    r = S * .045
    d.ellipse([c - r, c - r, c + r, c + r], fill=0)


def g_repeat(d, S):
    w = int(S * .09)
    d.arc([S * .16, S * .16, S * .84, S * .84], 200, 340, fill=255, width=w)
    d.arc([S * .16, S * .16, S * .84, S * .84], 20, 160, fill=255, width=w)
    d.polygon([(S * .76, S * .2), (S * .9, S * .4), (S * .68, S * .44)], fill=255)
    d.polygon([(S * .24, S * .8), (S * .1, S * .6), (S * .32, S * .56)], fill=255)


def g_star(d, S):
    c = S / 2
    pts = []
    for i in range(10):
        a = math.pi * 2 * i / 10 - math.pi / 2
        r = S * (.4 if i % 2 == 0 else .17)
        pts.append((c + r * math.cos(a), c + S * .03 + r * math.sin(a)))
    d.polygon(pts, fill=255)


def g_trophy(d, S):
    d.pieslice([S * .26, S * .02, S * .74, S * .62], 0, 180, fill=255)
    d.rectangle([S * .26, S * .16, S * .74, S * .32], fill=255)
    w = int(S * .05)
    d.arc([S * .1, S * .2, S * .36, S * .48], 90, 270, fill=255, width=w)
    d.arc([S * .64, S * .2, S * .9, S * .48], 270, 90, fill=255, width=w)
    d.rectangle([S * .45, S * .6, S * .55, S * .74], fill=255)
    d.rounded_rectangle([S * .3, S * .74, S * .7, S * .86], S * .03, fill=255)


def g_lock(d, S):
    d.rounded_rectangle([S * .24, S * .44, S * .76, S * .84], S * .06, fill=255)
    d.arc([S * .32, S * .16, S * .68, S * .6], 180, 360, fill=255, width=int(S * .08))
    d.rectangle([S * .32, S * .36, S * .4, S * .46], fill=255)
    d.rectangle([S * .6, S * .36, S * .68, S * .46], fill=255)


def g_user(d, S):
    d.ellipse([S * .34, S * .14, S * .66, S * .46], fill=255)
    d.pieslice([S * .16, S * .52, S * .84, S * 1.18], 180, 360, fill=255)


for n, f in (('film', g_film), ('clock', g_clock), ('tv', g_tv), ('check', g_check), ('flame', g_flame),
             ('calendar', g_calendar), ('popcorn', g_popcorn), ('moon', g_moon), ('mask', g_mask),
             ('reel', g_reel), ('repeat', g_repeat), ('star', g_star), ('trophy', g_trophy),
             ('lock', g_lock), ('user', g_user)):
    glyph(n, f)
print('art ok')
