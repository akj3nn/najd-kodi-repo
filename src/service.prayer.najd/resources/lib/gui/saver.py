# -*- coding: utf-8 -*-
"""شاشة التوقف: the board's sky, the time and the next prayer in the middle of the screen,
an optional sun / moon that crosses the sky with the real time, and optional dimming.
The middle block drifts a little every minute so nothing stays burnt in one place.
حالة الجو (اختيارية): غيوم ومطر وثلج وضباب وغبار وبرق حسب جو المدينة الحالي، من Open-Meteo.
بدون إنترنت تبقى الشاشة مثل ما هي."""
import os
import math
import random
import threading
import time
from datetime import datetime, timedelta

import xbmc
import xbmcaddon
import xbmcgui
import xbmcvfs

from resources.lib.core import cities, i18n, weather
from resources.lib.core.prayer_engine import name_of, as_datetime
from resources.lib.gui.window import (day_times, next_prayer, _period, _h12, _chars, _greg_to_hijri,
                                      _s, nm_key, dialog_xml)

GLOW_ID, SUN_ID, MOON_ID, SHOOT_ID, BLOCK_ID, DIM_ID, LEVEL_BAR = 19, 20, 21, 30, 100, 900, 901
SYNODIC = 29.530588853
NEW_MOON_EPOCH = 947182440.0   # 2000-01-06 18:14 UTC, a new moon
MOON_PHASES = 24
SUN_BOX, GLOW_BOX, MOON_BOX = 600, 700, 300
SKY_EVERY = 5   # seconds between sun / moon moves (it travels well under a pixel a second)
LEVEL_BAR_X, LEVEL_BAR_W = 680, 560
LEVEL_MIN, LEVEL_STEP = 10, 5
UP, DOWN, LEFT, RIGHT = 3, 4, 1, 2
OK_KEYS = (7, 100)          # select, mouse click
BACK_KEYS = (9, 10, 92)    # parent dir, previous menu, back
# rises at the bottom right, crosses above the middle block, sets at the bottom left
ARC_RIGHT, ARC_LEFT, ARC_BASE, ARC_TOP = 1800, 120, 980, 150
DRIFT_X, DRIFT_Y = 90, 60
VEIL_ID, HAZE_ID, FLASH_ID, CLOUD_IDS = 40, 43, 44, (411, 412, 413, 414)
WX_RETRY = 5 * 60          # لو فشل الجلب نعيد المحاولة بعد 5 دقائق
# لكل حالة: (ستارة ARGB, غيوم ARGB, ضباب ARGB, سطوع الشمس/القمر, نجوم؟, غيوم؟, مطر, ثلج؟, ضباب؟)
WX_LOOK = {
    'clear':   ('00000000', '00FFFFFF', '00FFFFFF', 'FF', True,  False, '',        False, False),
    'partly':  ('00000000', '99FFFFFF', '00FFFFFF', 'FF', True,  True,  '',        False, False),
    'cloudy':  ('50101826', 'E6C8D0DC', '00FFFFFF', '70', False, True,  '',        False, False),
    'fog':     ('30202830', '80D0D6DE', 'C0E6EAF0', '60', False, True,  '',        False, True),
    'dust':    ('40402A10', '00FFFFFF', 'D0D8A870', '80', False, False, '',        False, True),
    'drizzle': ('5A0C1420', 'E6A8B2C0', '00FFFFFF', '60', False, True,  'drizzle', False, False),
    'rain':    ('78080E18', 'F08C96A6', '00FFFFFF', '40', False, True,  'rain',    False, False),
    'storm':   ('9A05080F', 'FF6A7282', '00FFFFFF', '30', False, True,  'rain',    False, False),
    'snow':    ('40182030', 'E6E4E8F0', '00FFFFFF', '70', False, True,  '',        True,  False),
}


class _Watch(xbmc.Monitor):
    def __init__(self, on_end):
        super(_Watch, self).__init__()
        self.on_end = on_end

    def onScreensaverDeactivated(self):
        self.on_end()


class SaverWindow(xbmcgui.WindowXMLDialog):
    def __new__(cls, *args, **kwargs):
        return super(SaverWindow, cls).__new__(cls, *args)

    def __init__(self, *args, **kwargs):
        super(SaverWindow, self).__init__(*args)
        self.addon = kwargs.get('addon')
        self._stop = threading.Event()
        self._minute = None
        self._drift_at = 0
        self._sky_at = 0
        self._shoot_at = time.time() + random.uniform(8, 20)
        self.adjust = kwargs.get('adjust', False)
        self.level = 100
        self._wx = None           # آخر حالة جو {'kind','temp',...}
        self._wx_at = 0           # متى آخر محاولة جلب
        self._wx_busy = False
        self._flash_at = 0

    def onInit(self):
        a = self.addon
        self.setProperty('NajdSaver.Style', _s(a, 'ss_style', '0'))
        try:
            self.level = max(LEVEL_MIN, min(100, int(_s(a, 'ss_level', '100') or 100)))
        except ValueError:
            self.level = 100
        self.setProperty('NajdSaver.Adjust', 'true' if self.adjust else '')
        self.setProperty('NajdSaver.Hint', i18n.tr('brightness_hint'))
        self._shoot_visible(False)
        self._apply_level()
        self._sun = _s(a, 'ss_sun', 'true') == 'true'
        self._wx_on = _s(a, 'ss_weather', 'true') == 'true'
        self._apply_wx(None)
        if self._wx_on:
            self._wx_fetch()
        self._tick(force=True)
        t = threading.Thread(target=self._loop)
        t.daemon = True
        t.start()

    def onAction(self, action):
        if not self.adjust:
            self.stop()       # a screensaver ends on any key
            return
        aid = action.getId()
        if aid in (UP, RIGHT):
            self.level = min(100, self.level + LEVEL_STEP)
            self._apply_level()
        elif aid in (DOWN, LEFT):
            self.level = max(LEVEL_MIN, self.level - LEVEL_STEP)
            self._apply_level()
        elif aid in OK_KEYS:
            self.addon.setSetting('ss_level', str(self.level))
            xbmcgui.Dialog().notification(i18n.tr('app'), i18n.tr('brightness_saved', n=self.level),
                                          self.addon.getAddonInfo('icon'), 2500)
            self.stop()
        elif aid in BACK_KEYS:
            self.stop()

    def onClick(self, cid):
        if not self.adjust:
            self.stop()

    def _apply_level(self):
        """Brightness = a black veil over everything: 100% shows the screen as it is."""
        alpha = int(round((100 - self.level) * 255 / 100.0))
        self.setProperty('NajdSaver.Level', str(self.level))
        self.setProperty('NajdSaver.LevelText', i18n.tr('brightness', n=self.level))
        try:
            self.getControl(DIM_ID).setColorDiffuse('%02X000000' % alpha)
            self.getControl(LEVEL_BAR).setWidth(max(1, int(LEVEL_BAR_W * self.level / 100.0)))
        except Exception:
            pass

    def stop(self):
        if not self._stop.is_set():
            self._stop.set()
            self.close()

    def _loop(self):
        while not self._stop.wait(1.0):
            try:
                self._tick()
            except Exception as exc:
                xbmc.log('[NajdPrayer] screensaver: %s' % exc, xbmc.LOGERROR)

    # ------------------------------------------------------------------
    def _tick(self, force=False):
        now = datetime.now()
        style = self.getProperty('NajdSaver.Style')
        key, dt, _d = next_prayer(self.addon, now)
        if key and dt and style == '1':          # the seconds countdown moves every second
            total = max(0, int((dt - now).total_seconds()))
            h, rem = divmod(total, 3600)
            m, sec = divmod(rem, 60)
            for i, c in enumerate(_chars('%02d:%02d:%02d' % (h, m, sec))):
                self.setProperty('NajdSaver.c%d' % i, c)
        if self._sun:
            self._shooting_star()
        if self._wx_on:
            self._weather_tick()
        if force or now.timestamp() - self._sky_at >= SKY_EVERY:
            self._sky_at = now.timestamp()
            self._place_sky(day_times(self.addon, now.date()), now)
        stamp = now.strftime('%Y%m%d%H%M')
        if stamp == self._minute and not force:
            return
        self._minute = stamp
        data = day_times(self.addon, now.date())

        hhmm, ampm = _h12(now)
        for i, c in enumerate(_chars(hhmm)):
            self.setProperty('NajdSaver.k%d' % i, c)
        self.setProperty('NajdSaver.AmPm', ampm)
        self.setProperty('NajdSaver.Period', _period(data, now.date(), now))

        a = self.addon
        try:
            hadj = int(_s(a, 'hijri_adjust', '0') or 0)
        except ValueError:
            hadj = 0
        hd_ = now.date() + timedelta(days=hadj)
        hy, hm, hd = _greg_to_hijri(hd_.year, hd_.month, hd_.day)
        city = cities.name_of(_s(a, 'city', '0'), _s(a, 'city_name', ''))
        day = i18n.weekday(now.weekday())
        hijri = i18n.hijri_date(hy, hm, hd)
        greg = i18n.greg_date(now)
        mode = _s(a, 'ss_date', '1')
        lines = {'0': [day + '  ' + hijri],
                 '1': [day + '  ' + hijri, greg],
                 '2': [day + '  ' + greg],
                 '3': [day + '  ' + hijri + '  •  ' + greg],
                 '4': []}.get(mode, [day + '  ' + hijri, greg])
        if _s(a, 'ss_city', 'true') == 'true':
            if lines:
                lines[0] += '  •  ' + city
            else:
                lines = [city]
        lines += ['', '']
        wx = self._wx_text()
        if wx:            # حالة الجو والحرارة في آخر سطر تاريخ
            if lines[1]:
                lines[1] += '  •  ' + wx
            elif lines[0]:
                lines[1] = wx
            else:
                lines[0] = wx
        self.setProperty('NajdSaver.Date', lines[0])
        self.setProperty('NajdSaver.Date2', lines[1])

        if key and dt:
            name = name_of(key, dt)
            friday_noon = key == 'dhuhr' and dt.weekday() == 4
            self.setProperty('NajdSaver.NextKey', nm_key('jumuah' if friday_noon else key))
            at = i18n.time_str(dt)
            words = i18n.duration(int((dt - now).total_seconds()))
            when = i18n.tr('in_dur', dur=words) if words else i18n.tr('in_soon')
            self.setProperty('NajdSaver.NextLine', i18n.tr('time_only', name=name, time=at) + '  •  ' + when)
            self.setProperty('NajdSaver.Lead', i18n.tr('adhan_in', name='%s %s' % (name, at)))

        if force or now.timestamp() - self._drift_at >= 60:
            self._drift_at = now.timestamp()
            self._drift()

    def _arc(self, frac):
        frac = min(1.0, max(0.0, frac))
        x = ARC_RIGHT - (ARC_RIGHT - ARC_LEFT) * frac
        y = ARC_TOP + (ARC_BASE - ARC_TOP) * (1 - math.sin(math.pi * frac)) ** 2
        return x, y

    def _place_sky(self, data, now):
        """The sun from sunrise to maghrib; the moon in its real phase along its own path
        (it rises later each day by its age); stars and shooting stars while the sun is down."""
        today = now.date()
        rise, sset = as_datetime(today, data.get('sunrise')), as_datetime(today, data.get('maghrib'))
        sun_up = bool(rise and sset and rise <= now < sset)
        sky = moon = ''
        if self._sun and sun_up:
            frac = (now - rise).total_seconds() / (sset - rise).total_seconds()
            alt = math.sin(math.pi * frac)
            # low sun: bigger, redder, a wide warm glow; high sun: small and white
            sky = 'sun_%d' % (0 if alt < 0.12 else 1 if alt < 0.3 else 2 if alt < 0.55 else 3 if alt < 0.8 else 4)
            x, y = self._arc(frac)
            try:
                self.getControl(SUN_ID).setPosition(int(x - SUN_BOX / 2), int(y - SUN_BOX / 2))
                glow = self.getControl(GLOW_ID)
                glow.setPosition(int(x - GLOW_BOX / 2), int(y - GLOW_BOX / 2))
                dim = self._wx_dim()
                glow.setColorDiffuse('%02XFFFFFF' % int(255 * (0.95 - 0.65 * alt) * dim))
                self.getControl(SUN_ID).setColorDiffuse('%02XFFFFFF' % int(255 * dim))
            except Exception:
                pass
        if self._sun:
            age = ((time.time() - NEW_MOON_EPOCH) / 86400.0) % SYNODIC
            lag = timedelta(hours=24.0 * age / SYNODIC)      # the moon runs this far behind the sun
            for back in (0, 1):
                d = today - timedelta(days=back)
                dd = data if back == 0 else day_times(self.addon, d)
                mr, ms = as_datetime(d, dd.get('sunrise')), as_datetime(d, dd.get('maghrib'))
                if mr and ms and mr + lag <= now < ms + lag:
                    frac = (now - mr - lag).total_seconds() / (ms - mr).total_seconds()
                    # a thin moon right next to the sun is lost in its glare
                    if 1.5 < age < SYNODIC - 1.5:
                        moon = '%02d' % (int(age / SYNODIC * MOON_PHASES) % MOON_PHASES)
                        x, y = self._arc(frac)
                        try:
                            c = self.getControl(MOON_ID)
                            c.setPosition(int(x - MOON_BOX / 2), int(y - MOON_BOX / 2))
                            c.setColorDiffuse('%02XFFFFFF' % int((0x99 if sun_up else 0xFF) * self._wx_dim()))
                        except Exception:
                            pass
                    break
        self.setProperty('NajdSaver.Sky', sky)
        self.setProperty('NajdSaver.Moon', moon)
        self._stars = not sun_up and self._wx_look()[4]   # الغيوم والمطر تغطي النجوم
        self.setProperty('NajdSaver.Stars', 'true' if self._stars else '')

    def _shooting_star(self):
        now = time.time()
        if not getattr(self, '_stars', False) or now < self._shoot_at or self._stop.is_set():
            return
        self._shoot_at = now + random.uniform(25, 75)
        t = threading.Thread(target=self._fly, args=(random.randint(150, 1000), random.randint(30, 240)))
        t.daemon = True
        t.start()

    def _fly(self, x0, y0, dx=560, dy=300, seconds=0.9, fps=30):
        """Fly the streak along its own angle, fading in and out (about one second)."""
        try:
            c = self.getControl(SHOOT_ID)
            steps = int(seconds * fps)
            for i in range(steps + 1):
                if self._stop.is_set():
                    break
                t = i / float(steps)
                e = t * t                                   # speeds up as it falls
                a = min(1.0, t / 0.15) * (1.0 if t < 0.65 else max(0.0, (1 - t) / 0.35))
                c.setPosition(int(x0 + dx * e), int(y0 + dy * e))
                c.setColorDiffuse('%02XFFFFFF' % int(255 * a))
                if i == 0:
                    c.setVisible(True)
                time.sleep(1.0 / fps)
            c.setVisible(False)
        except Exception:
            pass

    def _shoot_visible(self, on):
        try:
            self.getControl(SHOOT_ID).setVisible(on)
        except Exception:
            pass

    # ------------------------------------------------------------------ حالة الجو
    def _wx_look(self):
        kind = (self._wx or {}).get('kind') if self._wx_on else None
        return WX_LOOK.get(kind or 'clear', WX_LOOK['clear'])

    def _wx_dim(self):
        return int(self._wx_look()[3], 16) / 255.0

    def _wx_text(self):
        if not (self._wx_on and self._wx):
            return ''
        text = i18n.tr('wx_' + self._wx['kind'])
        if self._wx.get('temp') is not None:
            text += '  %d°' % self._wx['temp']
        return text

    def _weather_tick(self):
        now = time.time()
        wait = weather.REFRESH if self._wx else WX_RETRY
        if not self._wx_busy and now - self._wx_at >= wait:
            self._wx_fetch()
        if (self._wx or {}).get('kind') == 'storm' and now >= self._flash_at and not self._stop.is_set():
            self._flash_at = now + random.uniform(9, 30)
            t = threading.Thread(target=self._flash)
            t.daemon = True
            t.start()

    def _wx_fetch(self):
        """الجلب في خيط جانبي، عشان الشاشة ما تتأخر لو النت بطيء."""
        self._wx_busy = True
        self._wx_at = time.time()
        t = threading.Thread(target=self._wx_worker)
        t.daemon = True
        t.start()

    def _wx_worker(self):
        try:
            a = self.addon
            lat, lon, _tz = cities.resolve(_s(a, 'city', '0'), _s(a, 'latitude', '24.7136'),
                                           _s(a, 'longitude', '46.6753'), _s(a, 'utc_offset', '3'))
            cache = os.path.join(xbmcvfs.translatePath(a.getAddonInfo('profile')), 'weather.json')
            data = weather.current(lat, lon, cache)
            if self._stop.is_set():
                return
            if data or not self._wx:
                self._wx = data
            self._apply_wx(self._wx)
            self._minute = None            # يحدّث سطر التاريخ بالحالة الجديدة
            self._sky_at = 0               # ويعيد سطوع الشمس والقمر فورًا
        except Exception as exc:
            xbmc.log('[NajdPrayer] weather: %s' % exc, xbmc.LOGWARNING)
        finally:
            self._wx_busy = False

    def _apply_wx(self, data):
        look = self._wx_look()
        veil, cloud, haze, _dim, _stars, clouds, rain, snow, hazy = look
        try:
            self.getControl(VEIL_ID).setColorDiffuse(veil)
            for cid in CLOUD_IDS:
                self.getControl(cid).setColorDiffuse(cloud)
            self.getControl(HAZE_ID).setColorDiffuse(haze)
        except Exception:
            pass
        self.setProperty('NajdSaver.WxClouds', 'true' if clouds else '')
        self.setProperty('NajdSaver.WxRain', 'true' if rain == 'rain' else '')
        self.setProperty('NajdSaver.WxDrizzle', 'true' if rain == 'drizzle' else '')
        self.setProperty('NajdSaver.WxSnow', 'true' if snow else '')
        self.setProperty('NajdSaver.WxHaze', 'true' if hazy else '')
        self.setProperty('NajdSaver.Wx', (data or {}).get('kind', '') if self._wx_on else '')

    def _flash(self):
        """برق: ومضة أو ومضتين سريعة تغطي الشاشة."""
        try:
            c = self.getControl(FLASH_ID)
            for peak in ((0xB0, 0.06), (0x50, 0.05), (0xE0, 0.08))[:random.choice((2, 3))]:
                if self._stop.is_set():
                    break
                c.setColorDiffuse('%02XFFFFFF' % peak[0])
                time.sleep(peak[1])
                c.setColorDiffuse('00FFFFFF')
                time.sleep(random.uniform(0.06, 0.18))
        except Exception:
            pass

    def _drift(self):
        try:
            self.getControl(BLOCK_ID).setPosition(random.randint(-DRIFT_X, DRIFT_X), random.randint(-DRIFT_Y, DRIFT_Y))
        except Exception:
            pass


def run(adjust=False):
    addon = xbmcaddon.Addon('service.prayer.najd')
    path = addon.getAddonInfo('path')
    i18n.refresh()
    win = SaverWindow(dialog_xml('saver.xml'), path, 'Default', '1080i', addon=addon, adjust=adjust)
    watch = None if adjust else _Watch(win.stop)
    win.doModal()
    del watch
    del win
