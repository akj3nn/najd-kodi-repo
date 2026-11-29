# Artwork of script.najd.home («واجهة نجد»): light background, rounded masks, shadows, gradients, icons.
#     python3 tools/najd-home/make_art.py src/script.najd.home
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFilter

ADDON = sys.argv[1]
MEDIA = os.path.join(ADDON, 'resources', 'skins', 'Default', 'media')
os.makedirs(MEDIA, exist_ok=True)
SS = 4


def save(img, name):
    img.save(os.path.join(MEDIA, name), optimize=True)


def rounded(w, h, r, fill=(255, 255, 255, 255)):
    img = Image.new('RGBA', (w * SS, h * SS), (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle([0, 0, w * SS - 1, h * SS - 1], r * SS, fill=fill)
    return img.resize((w, h), Image.LANCZOS)


def shadow(w, h, r, blur, alpha=70):
    pad = blur * 3
    img = Image.new('RGBA', (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle([pad, pad + blur // 2, pad + w, pad + h + blur // 2], r, fill=(20, 30, 50, alpha))
    return img.filter(ImageFilter.GaussianBlur(blur))


def background(w=1920, h=1080):
    img = Image.new('RGB', (w, h))
    d = ImageDraw.Draw(img)
    top, bot = (241, 238, 233), (226, 230, 236)
    for y in range(h):
        t = y / (h - 1)
        d.line([(0, y), (w, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(top, bot)))
    glow = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([w * .55, -h * .5, w * 1.25, h * .5], fill=(233, 185, 73, 38))
    img = img.convert('RGBA')
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(180)))
    return img.convert('RGB')


def hgrad(w, h, rtl=True):
    """Dark on the text side (right in RTL) fading to transparent."""
    img = Image.new('RGBA', (w, h))
    d = ImageDraw.Draw(img)
    for x in range(w):
        t = x / (w - 1)
        t = t if rtl else 1 - t
        a = int(235 * max(0.0, min(1.0, (t - 0.25) / 0.6)) ** 1.4)
        d.line([(x, 0), (x, h)], fill=(10, 12, 18, a))
    return img


def vgrad(w, h):
    img = Image.new('RGBA', (w, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        a = int(200 * max(0.0, (y / (h - 1) - 0.45) / 0.55) ** 1.5)
        d.line([(0, y), (w, y)], fill=(10, 12, 18, a))
    return img


def glyph(name, size=64):
    img = Image.new('RGBA', (size * SS, size * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    u = SS * size / 64.0
    W = (255, 255, 255, 255)

    def P(*pts):
        return [(x * u, y * u) for x, y in pts]
    if name == 'play':
        d.polygon(P((20, 10), (54, 32), (20, 54)), fill=W)
    elif name == 'plus':
        d.rounded_rectangle(P((29, 10), (35, 54)), 3 * u, fill=W)
        d.rounded_rectangle(P((10, 29), (54, 35)), 3 * u, fill=W)
    elif name == 'clock':
        d.ellipse(P((6, 6), (58, 58)), outline=W, width=int(5 * u))
        d.line(P((32, 32), (32, 16)), fill=W, width=int(5 * u))
        d.line(P((32, 32), (44, 38)), fill=W, width=int(5 * u))
    elif name == 'search':
        d.ellipse(P((8, 8), (44, 44)), outline=W, width=int(6 * u))
        d.line(P((40, 40), (56, 56)), fill=W, width=int(8 * u))
    elif name == 'gear':
        for k in range(8):
            a = k * math.pi / 4
            d.line(P((32 + 14 * math.cos(a), 32 + 14 * math.sin(a)), (32 + 26 * math.cos(a), 32 + 26 * math.sin(a))),
                   fill=W, width=int(9 * u))
        d.ellipse(P((15, 15), (49, 49)), fill=W)
        d.ellipse(P((25, 25), (39, 39)), fill=(0, 0, 0, 0))
    elif name == 'film':
        d.rounded_rectangle(P((8, 14), (56, 50)), 6 * u, outline=W, width=int(5 * u))
        for y in (20, 30, 40):
            d.rectangle(P((12, y), (16, y + 4)), fill=W)
            d.rectangle(P((48, y), (52, y + 4)), fill=W)
        d.polygon(P((27, 24), (40, 32), (27, 40)), fill=W)
    elif name == 'tv':
        d.rounded_rectangle(P((6, 12), (58, 46)), 6 * u, outline=W, width=int(5 * u))
        d.line(P((22, 54), (42, 54)), fill=W, width=int(5 * u))
    elif name == 'star':
        pts = []
        for k in range(10):
            r = 26 if k % 2 == 0 else 11
            a = -math.pi / 2 + k * math.pi / 5
            pts.append((32 + r * math.cos(a), 34 + r * math.sin(a)))
        d.polygon(P(*pts), fill=W)
    elif name == 'moon':
        d.ellipse(P((8, 8), (56, 56)), fill=W)
        d.ellipse(P((22, 2), (66, 46)), fill=(0, 0, 0, 0))
    elif name == 'user':
        d.ellipse(P((20, 6), (44, 30)), fill=W)
        d.pieslice(P((8, 34), (56, 82)), 180, 360, fill=W)
    elif name == 'apps':
        for x, y in ((8, 8), (36, 8), (8, 36), (36, 36)):
            d.rounded_rectangle(P((x, y), (x + 20, y + 20)), 5 * u, fill=W)
    return img.resize((size, size), Image.LANCZOS)


def logo(size=512):
    S = size * SS
    img = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, S - 1, S - 1], S * .22, fill=(18, 22, 32, 255))
    # a TV screen with the Najd gold star
    d.rounded_rectangle([S * .18, S * .26, S * .82, S * .70], S * .06, outline=(255, 255, 255, 255), width=int(S * .045))
    d.line([(S * .38, S * .80), (S * .62, S * .80)], fill=(255, 255, 255, 255), width=int(S * .045))
    pts = []
    for k in range(10):
        r = S * (.12 if k % 2 == 0 else .05)
        a = -math.pi / 2 + k * math.pi / 5
        pts.append((S * .5 + r * math.cos(a), S * .48 + r * math.sin(a)))
    d.polygon(pts, fill=(233, 185, 73, 255))
    return img.resize((size, size), Image.LANCZOS)


def background_dark(w=1920, h=1080):
    img = Image.new('RGB', (w, h))
    d = ImageDraw.Draw(img)
    top, bot = (30, 35, 46), (12, 14, 20)
    for y in range(h):
        t = y / (h - 1)
        d.line([(0, y), (w, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(top, bot)))
    glow = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([w * .35, -h * .6, w * 1.2, h * .45], fill=(90, 120, 190, 40))
    img = img.convert('RGBA')
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(200)))
    return img.convert('RGB')


def shade(w=1920, h=1080):
    """Darkens the artwork echo behind the evening look: lighter at the top, almost black at the bottom."""
    img = Image.new('RGBA', (w, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / (h - 1)
        d.line([(0, y), (w, y)], fill=(12, 14, 20, int(150 + 95 * t)))
    return img


def stroke(size=96, r=24, width=2, alpha=255):
    img = Image.new('RGBA', (size * SS, size * SS), (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle([0, 0, size * SS - 1, size * SS - 1], r * SS, outline=(255, 255, 255, alpha),
                                          width=width * SS)
    return img.resize((size, size), Image.LANCZOS)


def glass(size=96, r=24):
    """Frosted panel: brighter top edge fading down, used with a colordiffuse for its strength."""
    img = Image.new('RGBA', (size * SS, size * SS), (0, 0, 0, 0))
    m = Image.new('L', img.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, size * SS - 1, size * SS - 1], r * SS, fill=255)
    g = Image.new('L', img.size)
    gd = ImageDraw.Draw(g)
    for y in range(size * SS):
        gd.line([(0, y), (size * SS, y)], fill=int(255 - 70 * (y / (size * SS))))
    img.putalpha(Image.composite(g, Image.new('L', img.size, 0), m))
    img = Image.composite(Image.new('RGBA', img.size, (255, 255, 255, 255)), img, Image.new('L', img.size, 0))
    white = Image.new('RGBA', img.size, (255, 255, 255, 0))
    white.putalpha(img.getchannel('A'))
    return white.resize((size, size), Image.LANCZOS)


def glow(size=128, r=30, blur=10):
    """Soft ring of light around a focused tile."""
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    pad = blur * 2
    ImageDraw.Draw(img).rounded_rectangle([pad, pad, size - pad, size - pad], r, outline=(255, 255, 255, 255), width=6)
    img = img.filter(ImageFilter.GaussianBlur(blur))
    ImageDraw.Draw(img).rounded_rectangle([pad, pad, size - pad, size - pad], r, outline=(255, 255, 255, 255), width=3)
    return img


def caps(w, h, r, color):
    """Corner caps in the colour under a card: rounds a cropped image (Kodi 20 masks do not crop)."""
    img = Image.new('RGBA', (w * SS, h * SS), color + (255,))
    ImageDraw.Draw(img).rounded_rectangle([0, 0, w * SS - 1, h * SS - 1], r * SS, fill=(0, 0, 0, 0))
    return img.resize((w, h), Image.LANCZOS)


if __name__ == '__main__':
    background().save(os.path.join(MEDIA, 'bg_light.jpg'), quality=90)
    background().save(os.path.join(ADDON, 'fanart.jpg'), quality=88)
    save(logo(512), 'logo.png')
    logo(512).save(os.path.join(ADDON, 'icon.png'))
    Image.new('RGBA', (8, 8), (255, 255, 255, 255)).save(os.path.join(MEDIA, 'white.png'))
    # masks (white = visible) used as diffuse to round images
    save(rounded(1390, 360, 28), 'mask_hero.png')
    save(rounded(340, 150, 18), 'mask_side.png')
    save(rounded(330, 186, 18), 'mask_card.png')
    save(rounded(140, 96, 20), 'mask_app.png')
    save(rounded(124, 124, 26), 'mask_tile.png')
    # shapes
    save(rounded(96, 96, 24), 'round24.png')
    save(rounded(64, 64, 32), 'pill.png')
    save(rounded(32, 32, 16), 'dot.png')
    save(shadow(330, 186, 18, 14), 'shadow_card.png')
    save(shadow(124, 124, 26, 10), 'shadow_app.png')
    save(shadow(1390, 360, 28, 24, 60), 'shadow_hero.png')
    save(hgrad(1390, 360), 'grad_hero.png')
    bgimg = background()
    save(caps(1390, 360, 28, bgimg.getpixel((1200, 600))), 'caps_hero.png')
    under = tuple(int(c + (255 - c) * 0.5) for c in bgimg.getpixel((250, 600)))     # 50% white panel over bg
    save(caps(340, 150, 18, under), 'caps_side.png')
    save(vgrad(330, 186), 'grad_card.png')
    # evening look
    dbg = background_dark()
    dbg.save(os.path.join(MEDIA, 'bg_dark.jpg'), quality=90)
    save(shade(), 'shade_dark.png')
    save(caps(1390, 360, 28, dbg.getpixel((1200, 600))), 'caps_hero_dark.png')
    dunder = tuple(int(c + (255 - c) * 0.10) for c in dbg.getpixel((250, 600)))     # 10% white glass over bg
    save(caps(340, 150, 18, dunder), 'caps_side_dark.png')
    save(glass(), 'glass.png')
    save(stroke(), 'stroke.png')
    save(glow(), 'glow.png')
    save(rounded(128, 128, 64), 'mask_circle.png')
    for g in ('play', 'plus', 'clock', 'search', 'gear', 'apps', 'film', 'tv', 'star', 'moon', 'user'):
        save(glyph(g), 'i_%s.png' % g)
        dark = glyph(g, 128)                                   # dark copy for the white app tiles
        dark.paste((28, 32, 44, 255), (0, 0), dark)
        save(dark, 'd_%s.png' % g)
    print('ok')
