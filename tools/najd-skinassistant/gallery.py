# Renders every screen of Najd Skin Assistant with a realistic state (for documentation).
#
#     python3 tools/najd-skinassistant/gallery.py <skin.arctic.fuse.3 folder> <out_dir>
#
# The state: a fresh Arctic Fuse 3 (home file not generated yet), a few user edits with backups,
# two broken widgets, tested widgets, a saved layout and a saved look.
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import preview as PV  # noqa: E402

SKIN_DIR, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)

# Arabic names for the few Kodi core strings the skin's settings use (Kodi shows these itself)
CORE = {10000: 'الرئيسية', 480: 'المظهر', 14206: 'الواجهة', 33029: 'التفاصيل', 14086: 'التشغيل', 137: 'البحث',
        342: 'أفلام', 20343: 'مسلسلات', 2: 'موسيقى', 636: 'مخصص', 24001: 'الإضافات', 24020: 'تهيئة',
        14078: 'الألوان', 31085: 'البث المباشر'}
c = PV.make_controller(SKIN_DIR, 'skin.arctic.fuse.3', scan=False)
import xbmc  # noqa: E402  (the fake module, installed by make_controller)

xbmc.getLocalizedString = lambda n: CORE.get(n, '')
ctx, fk = c.ctx, c.fk

# ---------- realistic state ----------
from resources.lib.menus.model import MenuEditor  # noqa: E402
from resources.lib.ux.layouts import Layouts  # noqa: E402
from resources.lib.ux.skinoptions import Looks, LookChanger  # noqa: E402
from resources.lib.widgets.inspector import Inspector, collect  # noqa: E402
from resources.lib.diagnostics.engine import DiagnosticEngine  # noqa: E402
from resources.lib.ux.sections import SectionBuilder  # noqa: E402

refs = dict((r.name, r) for r in ctx.skin.menus())
Layouts(ctx).save('رئيسيتي الأصلية')
for e in SectionBuilder(ctx).theme_editors('najd'):
    e.save('الثيم «نجد الكلاسيكي»')
ed = MenuEditor(ctx, refs['homewidgets'])
ed.add(None, None, {'label': 'قناتي القديمة', 'path': 'plugin://plugin.video.oldchannel/list', 'target': 'videos'})
ed.add(None, None, {'label': 'ودجت بلا مسار', 'path': '', 'target': 'videos'})
ed.save('إضافة ودجات')
LookChanger(ctx).run(['Skin.SetString(focuscolor.name,ffe9b949)'], 'لون التمييز: ذهبي نجد')
Looks(ctx).save('مظهر السهرة')
fk.skin_bools.update({'Spotlight.EnableSlide', 'TMDbHelper.EnableBlur'})
fk.skin_strings['focuscolor.name'] = 'ffe9b949'
fk.settings['lookandfeel.skinzoom'] = 4

# widget results: most work, one is empty right now, one is slow
ins = Inspector(ctx)
for i, w in enumerate(collect(ctx.skin)):
    if w.disabled:
        continue
    st, msg = ins.static_check(w)
    if st:
        res = {'status': st, 'count': None, 'took': 0, 'error': msg}
    elif 'InProgress' in w.path:
        res = {'status': 'empty', 'count': 0, 'took': 0.4, 'error': ''}
    elif i % 9 == 4:
        res = {'status': 'timeout', 'count': None, 'took': 20.0, 'error': 'لم يستجب خلال 20 ثانية'}
    else:
        res = {'status': 'ok', 'count': 20 + (i * 7) % 60, 'took': 0.6 + (i % 5) * 0.4, 'error': ''}
    res['time'] = 1796570000 + i * 60
    ins.results.put(w.path, res)
ins.results.save()
DiagnosticEngine(ctx).run()

# ---------- screens ----------
from resources.lib.ui.controller import MenuEditView  # noqa: E402
from resources.lib.ui.customize import LightView, SkinSettingsView, ThemesView  # noqa: E402
from resources.lib.ux.skinoptions import SkinOptions  # noqa: E402


def shot(name, section=None, push=None, focus=200, select=None, props=None, prepare=None):
    c.stacks.clear()
    if section:
        c.goto(section)
    if push:
        c.push(push())
    if prepare:
        prepare()
    path = os.path.join(OUT, name + '.png')
    PV.render(c, path, focus, select, props)
    print('wrote', path)


def row_index(label_part):
    return next(i for i, r in enumerate(c.rows()) if label_part in r.label)


shot('01-dashboard', 'dashboard', focus=100)
shot('02-scan', 'scan', select=3)
shot('03-repair', 'repair', select=0)
shot('04-home', 'home', select=3)


def hubs_editor():
    v = MenuEditView(c, refs['hubs'])
    v.ed.move((2,), -1)
    return v


shot('05-home-edit', 'home', push=hubs_editor, select=0)
shot('06-widgets', 'widgets', select=4)
c.stacks.clear()
c.goto('widgets')
shot('07-widgets-broken', 'widgets', select=row_index('قناتي القديمة'))
shot('08-shortcuts', 'shortcuts', select=2)
shot('09-customize', 'customize', select=1)
shot('10-themes', 'customize', push=lambda: ThemesView(c), select=2)
c.goto('customize')
shot('11-colours', 'customize', select=row_index('لون التمييز'))
cat = SkinOptions(ctx).catalog()
title, items = next((t, i) for t, i in cat if any(x.toggle for x in i))
shot('12-skin-settings', 'customize', push=lambda: SkinSettingsView(c, title, items), select=1)
shot('13-light', 'customize', push=lambda: LightView(c), select=0)
c.goto('customize')
shot('14-looks', 'customize', select=row_index('مظهر السهرة'))
shot('15-backup', 'backup', select=3)
shot('16-log', 'log', select=2)
shot('17-settings', 'settings', select=0)
shot('18-busy', 'widgets', select=4, props={'Najd.Busy': 'true', 'Najd.BusyText': 'جارٍ اختبار الودجات…',
                                             'Najd.Progress': '7 / 31  كوري: مسلسلات الأكثر شهرة'})
print(json.dumps(sorted(os.listdir(OUT)), ensure_ascii=False))

# ---------- «صمم ثيمك» over an illustrated home screen ----------
from PIL import Image, ImageDraw, ImageFont  # noqa: E402
from resources.lib.ui import studio as ST  # noqa: E402

PV.SKIN_PATHS = fk.translate
FONT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 30)
SMALL = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 24)


def mock_home():
    """Stand-in for the real Kodi home behind the panel: the skin's chosen background and a focus frame in
    the chosen accent colour (in Kodi the real Arctic Fuse home is visible here)."""
    bg = fk.skin_strings.get('Background.Image') or 'special://skin/extras/backgrounds/blur/purple_blur.jpg'
    img = Image.open(fk.translate(bg)).convert('RGBA').resize((1920, 1080))
    acc = fk.skin_strings.get('focuscolor.name') or 'ffffffff'
    rgb = tuple(int(acc[i:i + 2], 16) for i in (2, 4, 6))
    layer = Image.new('RGBA', img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.text((1860, 70), 'الرئيسية', font=FONT, fill=(255, 255, 255, 255), anchor='ra', direction='rtl')
    for r, (y, h, w, n) in enumerate(((190, 300, 200, 5), (600, 210, 330, 3))):
        x = 1860
        for k in range(n):
            box = [x - w, y, x, y + h]
            d.rounded_rectangle(box, 14, fill=(255, 255, 255, 46))
            if r == 0 and k == 0:
                d.rounded_rectangle([box[0] - 6, box[1] - 6, box[2] + 6, box[3] + 6], 18, outline=rgb + (255,), width=7)
            x -= w + 24
    d.text((1860, 1030), 'رسم توضيحي — في كودي تظهر رئيسيتك الحقيقية هنا وتتغير مباشرة', font=SMALL,
           fill=(255, 255, 255, 170), anchor='ra', direction='rtl')
    img.alpha_composite(layer)
    return img


class NoDialogs(object):
    def notify(self, *a, **k):
        pass


def studio_shot(name, prepare=None, key=None):
    w = ST.StudioWindow('najd-studio.xml', '', ctx=ctx, dialogs=NoDialogs())
    w.onInit()
    if prepare:
        prepare(w.studio)
        w.refresh()
    sel = next(i for i, r in enumerate(w.rows) if r[0] == 'option' and r[2].key == key) if key else \
        w.getControl(300).getSelectedPosition()
    path = os.path.join(OUT, name + '.png')
    PV.render_studio(w, path, sel, mock_home())
    print('wrote', path)
    return w


# start from the skin defaults so the designer's changes are visible
for k in ('focuscolor.name', 'Background.Image', 'Background.DialogImage'):
    fk.skin_strings.pop(k, None)
studio_shot('19-studio', key='scheme')


def aqua(st):
    opt = st.option('scheme')
    st.choose(opt, next(i for i, v in enumerate(opt.values) if v[2] == 'FF00B8D4'))


studio_shot('20-studio-scheme', aqua, key='scheme')


def gold(st):
    acc = st.option('accent')
    st.choose(acc, next(i for i, v in enumerate(acc.values) if v[1] == 'ffe9b949'))
    bg = st.option('background')
    st.choose(bg, next(i for i, v in enumerate(bg.values) if v[1].endswith('coal_blur.jpg')))
    dlg = st.option('dialog')
    st.choose(dlg, next(i for i, v in enumerate(dlg.values) if v[1] == 'Coal'))


studio_shot('21-studio-colour', gold, key='accent')


def later(st):
    ws = st.option('widget_style')
    st.choose(ws, next(i for i, v in enumerate(ws.values) if v[1] == 'Landscape'))
    z = st.option('zoom')
    st.choose(z, next(i for i, v in enumerate(z.values) if v[1] == 6))


studio_shot('22-studio-later', later, key='widget_style')
