# Writes resources/skins/Default/1080i/najd-stats.xml for script.najd.stats.
import sys

OUT = sys.argv[1]
WHITE, DIM, FAINT, GOLD, SKY, DARK, GREEN, ORANGE = (
    'FFFFFFFF', 'C8C8D4EA', '8CA9B8D4', 'FFE9B949', 'FF5A9BE0', 'FF0E1726', 'FF5CCB8A', 'FFF08A3C')
PANEL = '17FFFFFF'

P = lambda k: '$INFO[Window.Property(NajdStats.%s)]' % k
TAB = lambda t: 'String.IsEqual(Window.Property(NajdStats.Tab),%s)' % t

x = []
w = x.append


def label(l, t, wd, h, text, font='font13', color=WHITE, align='right', vis=None, extra=''):
    v = '<visible>%s</visible>' % vis if vis else ''
    w('<control type="label"><left>%d</left><top>%d</top><width>%d</width><height>%d</height><font>%s</font>'
      '<textcolor>%s</textcolor><align>%s</align><aligny>center</aligny><label>%s</label>%s%s</control>'
      % (l, t, wd, h, font, color, align, text, v, extra))


def image(l, t, wd, h, tex, diffuse=None, border=None, vis=None, extra='', cid=None):
    b = ' border="%d"' % border if border else ''
    c = '<colordiffuse>%s</colordiffuse>' % diffuse if diffuse else ''
    v = '<visible>%s</visible>' % vis if vis else ''
    i = ' id="%d"' % cid if cid else ''
    w('<control type="image"%s><left>%d</left><top>%d</top><width>%d</width><height>%d</height>'
      '<texture%s>%s</texture>%s%s%s</control>' % (i, l, t, wd, h, b, tex, c, v, extra))


def panel(l, t, wd, h, color=PANEL):
    image(l, t, wd, h, 'panel.png', color, 24)


def group(vis):
    w('<control type="group"><visible>%s</visible>' % vis)
    w('<animation effect="fade" start="0" end="100" time="220">Visible</animation>')


def end():
    w('</control>')


w('<?xml version="1.0" encoding="UTF-8"?>')
w('<!-- generated layout: 1920x1080, right-to-left -->')
w('<window>')
w('<defaultcontrol always="true">9101</defaultcontrol>')
w('<animation type="WindowOpen" reversible="false"><effect type="fade" start="0" end="100" time="300"/></animation>')
w('<animation type="WindowClose" reversible="false"><effect type="fade" start="100" end="0" time="200"/></animation>')
w('<controls>')
image(0, 0, 1920, 1080, 'bg.jpg')

# ---------------- header ----------------
image(1764, 40, 92, 92, 'logo.png', extra='<aspectratio>keep</aspectratio>')
label(1000, 44, 744, 50, '[B]إحصائيات نجد[/B]', 'font14')
label(1000, 92, 744, 40, P('Subtitle'), 'font13', DIM)
label(72, 44, 800, 50, '$INFO[System.Date]', 'font13', DIM, 'left')
label(72, 92, 800, 40, 'جارٍ تحليل مكتبتك…', 'font13', GOLD, 'left',
      vis='String.IsEqual(Window.Property(NajdStats.Loading),true)',
      extra='<animation effect="fade" start="100" end="35" time="700" pulse="true" condition="true">Conditional</animation>')
label(72, 92, 800, 40, P('Error'), 'font13', ORANGE, 'left', vis='!String.IsEmpty(Window.Property(NajdStats.Error))')

# ---------------- tabs ----------------
TABS = [(9101, 'overview', 'نظرة عامة', 1608), (9102, 'actors', 'الممثلون', 1356),
        (9103, 'history', 'سجل المشاهدة', 1104), (9104, 'achievements', 'الإنجازات', 852),
        (9105, None, 'الإعدادات', 288), (9106, None, 'تحديث', 72)]
DOWN = {'actors': 5000, 'history': 6000, 'achievements': 7000}
ids = [t[0] for t in TABS]
for n, (cid, key, text, left) in enumerate(TABS):
    wd = 240 if key else 200
    if key:
        image(left, 160, wd, 68, 'panel.png', '2EE9B949', 24, vis='%s + !Control.HasFocus(%d)' % (TAB(key), cid))
        image(left + wd // 2 - 30, 216, 60, 6, 'line.png', GOLD, 3, vis='%s + !Control.HasFocus(%d)' % (TAB(key), cid))
    nav = ''
    if n > 0:
        nav += '<onright>%d</onright>' % ids[n - 1]
    if n < len(ids) - 1:
        nav += '<onleft>%d</onleft>' % ids[n + 1]
    for k, target in DOWN.items():
        nav += '<ondown condition="%s">%d</ondown>' % (TAB(k), target)
    w('<control type="button" id="%d"><left>%d</left><top>160</top><width>%d</width><height>68</height>'
      '<label>%s</label><font>font13</font><align>center</align><aligny>center</aligny>'
      '<textcolor>%s</textcolor><focusedcolor>%s</focusedcolor>'
      '<texturefocus border="24" colordiffuse="%s">panel.png</texturefocus>'
      '<texturenofocus border="24" colordiffuse="%s">panel.png</texturenofocus>%s</control>'
      % (cid, left, wd, text, WHITE if key else DIM, DARK, GOLD, '0DFFFFFF' if key else '0AFFFFFF', nav))

READY = 'String.IsEqual(Window.Property(NajdStats.Ready),true)'

# ================= overview =================
group('%s + %s' % (TAB('overview'), READY))
CARDS = [(1428, 'film', GOLD, 'الأفلام المشاهدة', 'Movies', 'MoviesSub'),
         (984, 'clock', SKY, 'ساعات المشاهدة', 'Hours', 'HoursSub'),
         (540, 'tv', 'FF9C8CF0', 'الحلقات المشاهدة', 'Episodes', 'EpisodesSub'),
         (96, 'flame', ORANGE, 'السلسلة الحالية (أيام)', 'Streak', 'StreakSub')]
for left, g, col, title, val, sub in CARDS:
    panel(left, 262, 420, 196)
    image(left + 420 - 24 - 60, 262 + 26, 60, 60, 'g_%s.png' % g, col)
    label(left + 24, 262 + 26, 300, 40, title, 'font13', DIM)
    label(left + 24, 262 + 74, 372, 74, '[B]%s[/B]' % P(val), 'font45', WHITE)
    label(left + 24, 262 + 148, 372, 34, P(sub), 'font13', FAINT)
label(96 + 24, 262 + 26, 180, 40, P('StreakHint'), 'font13', ORANGE, 'left',
      vis='!String.IsEmpty(Window.Property(NajdStats.StreakHint))',
      extra='<animation effect="fade" start="100" end="45" time="900" pulse="true" condition="true">Conditional</animation>')

# chart
panel(96, 482, 1164, 390)
label(120, 500, 1116, 44, 'ساعات المشاهدة — آخر ١٢ شهراً', 'font13', DIM)
CHART_RIGHT, CHART_W, BAR_W, BAR_BOTTOM = 1220, 1084, 52, 820
slot = CHART_W / 12.0
image(136, BAR_BOTTOM, CHART_W, 2, 'white.png', '26FFFFFF')
for i in range(12):
    sx = int(CHART_RIGHT - (i + 1) * slot)
    bx = int(sx + (slot - BAR_W) / 2)
    image(bx, BAR_BOTTOM - 1, BAR_W, 1, 'bar.png', GOLD if i == 11 else SKY, 12, cid=3001 + i)
    w('<control type="label" id="%d"><left>%d</left><top>%d</top><width>%d</width><height>36</height>'
      '<font>font13</font><textcolor>%s</textcolor><align>center</align><aligny>center</aligny>'
      '<label>%s</label></control>' % (3101 + i, sx, BAR_BOTTOM - 40, int(slot), WHITE if i == 11 else DIM,
                                        P('M%dValue' % i)))
    label(sx, BAR_BOTTOM + 8, int(slot), 36, P('M%dLabel' % i), 'font13', GOLD if i == 11 else FAINT, 'center')
label(136, 600, CHART_W, 60, 'لا توجد مشاهدات مؤرَّخة في آخر ١٢ شهراً', 'font13', FAINT, 'center',
      vis='String.IsEqual(Window.Property(NajdStats.ChartEmpty),true)')

# quick facts
panel(1284, 482, 564, 390)
label(1308, 500, 516, 44, 'حقائق سريعة', 'font13', DIM)
for i in range(8):
    y = 552 + i * 39
    if i:
        image(1308, y, 516, 1, 'white.png', '14FFFFFF')
    label(1308, y + 1, 516, 38, P('FactK%d' % i), 'font13', FAINT)
    label(1308, y + 1, 330, 38, P('FactV%d' % i), 'font13', WHITE, 'left')

# actors strip
panel(96, 896, 1752, 150)
image(1848 - 24 - 48, 896 + 30, 48, 48, 'g_star.png', GOLD)
label(1848 - 24 - 220, 896 + 84, 220, 40, 'أكثر الممثلين', 'font13', DIM, 'center')
for i in range(10):
    sx = 1608 - (i + 1) * 149
    vis = '!String.IsEmpty(Window.Property(NajdStats.A%dName))' % i
    w('<control type="group"><visible>%s</visible>' % vis)
    w('<control type="image"><left>%d</left><top>908</top><width>88</width><height>88</height>'
      '<texture fallback="avatar.png" diffuse="circle.png">%s</texture>'
      '<aspectratio scalediffuse="false">scale</aspectratio></control>' % (sx + 31, P('A%dThumb' % i)))
    image(sx + 31, 908, 88, 88, 'ring.png', '40FFFFFF')
    image(sx + 22, 904, 38, 38, 'circle.png', GOLD)
    label(sx + 22, 904, 38, 38, '[B]%d[/B]' % (i + 1), 'font13', DARK, 'center')
    label(sx + 4, 1000, 141, 34, P('A%dName' % i), 'font13', WHITE, 'center')
    end()
label(120, 940, 1400, 60, 'لم تُشاهَد أعمال فيها طاقم تمثيل بعد', 'font13', FAINT, 'center',
      vis='String.IsEmpty(Window.Property(NajdStats.A0Name))')
end()

# empty state
group('%s + %s + String.IsEqual(Window.Property(NajdStats.Empty),true)' % (TAB('overview'), READY))
panel(460, 300, 1000, 120, 'E6101C34')
label(480, 310, 960, 50, 'لا توجد مشاهدات بعد', 'font14', WHITE, 'center')
label(480, 358, 960, 50, 'شاهد فيلماً أو حلقة وارجع هنا — الإضافة تسجّل مشاهدتك تلقائياً', 'font13', DIM, 'center')
end()

# ================= actors =================
group('%s + %s' % (TAB('actors'), READY))
panel(96, 262, 620, 784)
w('<control type="group"><visible>Integer.IsGreater(Container(5000).NumItems,0)</visible>')
w('<control type="image"><left>256</left><top>300</top><width>300</width><height>300</height>'
  '<texture fallback="avatar.png" diffuse="circle.png">$INFO[Container(5000).ListItem.Art(thumb)]</texture>'
  '<aspectratio scalediffuse="false">scale</aspectratio><fadetime>200</fadetime></control>')
image(256, 300, 300, 300, 'ring.png', '66E9B949')
image(256 + 8, 300 + 8, 64, 64, 'circle.png', GOLD)
label(264, 308, 64, 64, '[B]$INFO[Container(5000).ListItem.Property(rank)][/B]', 'font14', DARK, 'center')
label(120, 616, 572, 50, '[B]$INFO[Container(5000).ListItem.Label][/B]', 'font14', WHITE, 'center')
label(120, 664, 572, 38, '$INFO[Container(5000).ListItem.Label2]', 'font13', GOLD, 'center')
label(120, 700, 572, 36, '$INFO[Container(5000).ListItem.Property(episodes)]', 'font13', DIM, 'center')
image(156, 748, 500, 1, 'white.png', '1FFFFFFF')
w('<control type="textbox"><left>136</left><top>764</top><width>540</width><height>262</height><font>font13</font>'
  '<textcolor>%s</textcolor><align>right</align><label>$INFO[Container(5000).ListItem.Property(titles)]</label>'
  '<autoscroll delay="4000" time="2000" repeat="6000">true</autoscroll></control>' % DIM)
end()
label(740, 600, 1108, 60, 'لم تُشاهَد أعمال فيها طاقم تمثيل بعد', 'font13', FAINT, 'center',
      vis='!Integer.IsGreater(Container(5000).NumItems,0)')


def actor_row(focused):
    r = []
    if focused:
        r.append('<control type="image"><left>0</left><top>2</top><width>1108</width><height>94</height>'
                 '<texture border="24" colordiffuse="24FFFFFF">panel.png</texture><visible>Control.HasFocus(5000)</visible></control>')
        r.append('<control type="image"><left>0</left><top>2</top><width>1108</width><height>94</height>'
                 '<texture border="24" colordiffuse="%s">panel_line.png</texture><visible>Control.HasFocus(5000)</visible></control>' % GOLD)
    r.append('<control type="label"><left>1038</left><top>0</top><width>60</width><height>98</height><font>font14</font>'
             '<textcolor>%s</textcolor><align>center</align><aligny>center</aligny><label>$INFO[ListItem.Property(rank)]</label></control>'
             % (GOLD if focused else FAINT))
    r.append('<control type="image"><left>950</left><top>11</top><width>76</width><height>76</height>'
             '<texture fallback="avatar.png" diffuse="circle.png">$INFO[ListItem.Art(thumb)]</texture>'
             '<aspectratio scalediffuse="false">scale</aspectratio></control>')
    r.append('<control type="label"><left>420</left><top>12</top><width>514</width><height>40</height><font>font14</font>'
             '<textcolor>FFFFFFFF</textcolor><align>right</align><aligny>center</aligny><label>$INFO[ListItem.Label]</label></control>')
    r.append('<control type="label"><left>420</left><top>52</top><width>514</width><height>34</height><font>font13</font>'
             '<textcolor>%s</textcolor><align>right</align><aligny>center</aligny><label>$INFO[ListItem.Label2]</label></control>' % DIM)
    r.append('<control type="image"><left>30</left><top>43</top><width>360</width><height>12</height>'
             '<texture colordiffuse="%s">prog_$INFO[ListItem.Property(step)].png</texture></control>' % (GOLD if focused else SKY))
    return ''.join(r)


w('<control type="list" id="5000"><left>740</left><top>262</top><width>1108</width><height>784</height>'
  '<onup>9102</onup><onleft>noop</onleft><onright>noop</onright><scrolltime tween="quadratic">200</scrolltime>'
  '<orientation>vertical</orientation>'
  '<itemlayout height="98" width="1108">%s</itemlayout><focusedlayout height="98" width="1108">%s</focusedlayout></control>'
  % (actor_row(False), actor_row(True)))
end()

# ================= history =================
group('%s + %s' % (TAB('history'), READY))
panel(96, 262, 480, 784)
image(300, 292, 72, 72, 'g_calendar.png', GOLD)
label(120, 376, 432, 80, '[B]%s[/B]' % P('HistoryCount'), 'font45', WHITE, 'center')
label(120, 452, 432, 38, 'مشاهدة في السجل', 'font13', DIM, 'center')
FILTERS = [(6101, 'all', 'الكل'), (6102, 'movie', 'الأفلام'), (6103, 'episode', 'الحلقات')]
for n, (cid, key, text) in enumerate(FILTERS):
    top = 520 + n * 76
    sel = 'String.IsEqual(Window.Property(NajdStats.Filter),%s)' % key
    image(128, top, 416, 64, 'panel.png', '2EE9B949', 24, vis='%s + !Control.HasFocus(%d)' % (sel, cid))
    image(128 + 416 - 18, top + 20, 6, 24, 'line.png', GOLD, 3, vis=sel)
    nav = '<onright>6000</onright><onleft>noop</onleft>'
    nav += '<onup>%d</onup>' % (FILTERS[n - 1][0] if n else 9103)
    if n < len(FILTERS) - 1:
        nav += '<ondown>%d</ondown>' % FILTERS[n + 1][0]
    w('<control type="button" id="%d"><left>128</left><top>%d</top><width>416</width><height>64</height>'
      '<label>%s</label><font>font13</font><align>right</align><aligny>center</aligny><textoffsetx>40</textoffsetx>'
      '<textcolor>%s</textcolor><focusedcolor>%s</focusedcolor>'
      '<texturefocus border="24" colordiffuse="%s">panel.png</texturefocus>'
      '<texturenofocus border="24" colordiffuse="0AFFFFFF">panel.png</texturenofocus>%s</control>'
      % (cid, top, text, WHITE, DARK, GOLD, nav))
w('<control type="textbox"><left>128</left><top>790</top><width>416</width><height>230</height><font>font13</font>'
  '<textcolor>%s</textcolor><align>right</align><label>سجّلت الإضافة %s مشاهدة بوقتها الفعلي.[CR]'
  'المدد المسبوقة بـ ≈ تقديرية من مكتبة كودي لما شوهد قبل تثبيت الإضافة.</label></control>' % (FAINT, P('HistoryLogged')))


def hist_row(focused):
    r = []
    if focused:
        r.append('<control type="image"><left>0</left><top>2</top><width>1248</width><height>108</height>'
                 '<texture border="24" colordiffuse="24FFFFFF">panel.png</texture><visible>Control.HasFocus(6000)</visible></control>')
        r.append('<control type="image"><left>0</left><top>2</top><width>1248</width><height>108</height>'
                 '<texture border="24" colordiffuse="%s">panel_line.png</texture><visible>Control.HasFocus(6000)</visible></control>' % GOLD)
    r.append('<control type="image"><left>1162</left><top>8</top><width>64</width><height>96</height>'
             '<texture fallback="poster.png">$INFO[ListItem.Art(thumb)]</texture><aspectratio>scale</aspectratio></control>')
    r.append('<control type="label"><left>420</left><top>14</top><width>720</width><height>42</height><font>font14</font>'
             '<textcolor>FFFFFFFF</textcolor><align>right</align><aligny>center</aligny><label>$INFO[ListItem.Label]</label></control>')
    r.append('<control type="label"><left>420</left><top>58</top><width>720</width><height>36</height><font>font13</font>'
             '<textcolor>%s</textcolor><align>right</align><aligny>center</aligny>'
             '<label>$INFO[ListItem.Property(kind)]$INFO[ListItem.Label2,  •  ]</label></control>' % DIM)
    r.append('<control type="label"><left>24</left><top>14</top><width>380</width><height>42</height><font>font13</font>'
             '<textcolor>%s</textcolor><align>left</align><aligny>center</aligny><label>$INFO[ListItem.Property(when)]</label></control>'
             % (GOLD if focused else WHITE))
    r.append('<control type="image"><left>24</left><top>63</top><width>26</width><height>26</height>'
             '<texture colordiffuse="%s">g_check.png</texture><visible>String.IsEqual(ListItem.Property(finished),true)</visible></control>' % GREEN)
    r.append('<control type="label"><left>60</left><top>58</top><width>344</width><height>36</height><font>font13</font>'
             '<textcolor>%s</textcolor><align>left</align><aligny>center</aligny><label>$INFO[ListItem.Property(duration)]</label></control>' % DIM)
    return ''.join(r)


w('<control type="list" id="6000"><left>600</left><top>262</top><width>1248</width><height>784</height>'
  '<onup>9103</onup><onleft>6101</onleft><onright>noop</onright><scrolltime tween="quadratic">200</scrolltime>'
  '<orientation>vertical</orientation>'
  '<itemlayout height="112" width="1248">%s</itemlayout><focusedlayout height="112" width="1248">%s</focusedlayout></control>'
  % (hist_row(False), hist_row(True)))
label(600, 600, 1248, 60, 'السجل فارغ', 'font13', FAINT, 'center',
      vis='String.IsEqual(Window.Property(NajdStats.HistoryEmpty),true)')
end()

# ================= achievements =================
group('%s + %s' % (TAB('achievements'), READY))
panel(96, 262, 480, 784)
image(276, 300, 120, 120, 'g_trophy.png', GOLD)
label(120, 432, 432, 80, '[B]%s[/B]  /  %s' % (P('AchDone'), P('AchTotal')), 'font45', WHITE, 'center')
label(120, 510, 432, 38, 'إنجازاً مفتوحاً', 'font13', DIM, 'center')
TIERS = [('diamond', 'ماسي'), ('gold', 'ذهبي'), ('silver', 'فضي'), ('bronze', 'برونزي')]
for n, (t, name) in enumerate(TIERS):
    y = 584 + n * 84
    image(128, y, 416, 72, 'panel.png', '0DFFFFFF', 24)
    image(544 - 16 - 56, y + 8, 56, 56, 'badge_%s.png' % t)
    label(200, y, 260, 72, name, 'font13', WHITE)
    label(152, y, 120, 72, '[B]%s[/B]' % P('Ach_%s' % t), 'font14', GOLD, 'left')
w('<control type="textbox"><left>128</left><top>930</top><width>416</width><height>100</height><font>font13</font>'
  '<textcolor>%s</textcolor><align>right</align><label>لكل مسار عدة مستويات: برونزي ثم فضي ثم ذهبي ثم ماسي.</label></control>' % FAINT)


def ach_row(focused):
    r = []
    if focused:
        r.append('<control type="image"><left>0</left><top>2</top><width>1248</width><height>108</height>'
                 '<texture border="24" colordiffuse="24FFFFFF">panel.png</texture><visible>Control.HasFocus(7000)</visible></control>')
        r.append('<control type="image"><left>0</left><top>2</top><width>1248</width><height>108</height>'
                 '<texture border="24" colordiffuse="%s">panel_line.png</texture><visible>Control.HasFocus(7000)</visible></control>' % GOLD)
    r.append('<control type="image"><left>1130</left><top>8</top><width>96</width><height>96</height>'
             '<texture>badge_$INFO[ListItem.Property(tier)].png</texture></control>')
    r.append('<control type="image"><left>1154</left><top>32</top><width>48</width><height>48</height>'
             '<texture colordiffuse="FFFFFFFF">g_$INFO[ListItem.Property(icon)].png</texture>'
             '<visible>String.IsEqual(ListItem.Property(started),true)</visible></control>')
    r.append('<control type="image"><left>1154</left><top>32</top><width>48</width><height>48</height>'
             '<texture colordiffuse="66FFFFFF">g_$INFO[ListItem.Property(icon)].png</texture>'
             '<visible>!String.IsEqual(ListItem.Property(started),true)</visible></control>')
    r.append('<control type="label"><left>440</left><top>8</top><width>670</width><height>40</height><font>font14</font>'
             '<textcolor>FFFFFFFF</textcolor><align>right</align><aligny>center</aligny><label>$INFO[ListItem.Label]</label></control>')
    r.append('<control type="label"><left>440</left><top>46</top><width>670</width><height>32</height><font>font13</font>'
             '<textcolor>%s</textcolor><align>right</align><aligny>center</aligny><label>$INFO[ListItem.Label2]</label></control>' % DIM)
    r.append('<control type="label"><left>440</left><top>76</top><width>670</width><height>30</height><font>font13</font>'
             '<textcolor>%s</textcolor><align>right</align><aligny>center</aligny><label>$INFO[ListItem.Property(levelinfo)]</label></control>' % FAINT)
    r.append('<control type="label"><left>30</left><top>18</top><width>360</width><height>36</height><font>font13</font>'
             '<textcolor>%s</textcolor><align>left</align><aligny>center</aligny><label>$INFO[ListItem.Property(progress)]</label></control>' % WHITE)
    r.append('<control type="label"><left>30</left><top>18</top><width>360</width><height>36</height><font>font13</font>'
             '<textcolor>%s</textcolor><align>right</align><aligny>center</aligny><label>✓</label>'
             '<visible>String.IsEqual(ListItem.Property(done),true)</visible></control>' % GREEN)
    r.append('<control type="image"><left>30</left><top>64</top><width>360</width><height>12</height>'
             '<texture colordiffuse="%s">prog_$INFO[ListItem.Property(step)].png</texture>'
             '<visible>String.IsEqual(ListItem.Property(done),true)</visible></control>' % GREEN)
    r.append('<control type="image"><left>30</left><top>64</top><width>360</width><height>12</height>'
             '<texture colordiffuse="%s">prog_$INFO[ListItem.Property(step)].png</texture>'
             '<visible>!String.IsEqual(ListItem.Property(done),true)</visible></control>' % GOLD)
    return ''.join(r)


w('<control type="list" id="7000"><left>600</left><top>262</top><width>1248</width><height>784</height>'
  '<onup>9104</onup><onleft>noop</onleft><onright>noop</onright><scrolltime tween="quadratic">200</scrolltime>'
  '<orientation>vertical</orientation>'
  '<itemlayout height="112" width="1248">%s</itemlayout><focusedlayout height="112" width="1248">%s</focusedlayout></control>'
  % (ach_row(False), ach_row(True)))
end()

# loading veil before the first result
group('!%s' % READY)
label(0, 560, 1920, 60, 'جارٍ تحليل مكتبتك…', 'font14', DIM, 'center',
      extra='<animation effect="fade" start="100" end="35" time="700" pulse="true" condition="true">Conditional</animation>')
end()

w('</controls>')
w('</window>')

xml = '\n'.join(s for s in x if s)
open(OUT, 'w', encoding='utf-8').write(xml + '\n')
print('xml ok', len(xml))
