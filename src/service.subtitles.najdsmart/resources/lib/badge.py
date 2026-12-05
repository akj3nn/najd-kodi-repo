# -*- coding: utf-8 -*-
"""Najd's messages on top of the fullscreen video (window 12005): bigger yellow text with a
black outline, so it reads over any picture.

Controls are added to Kodi's own video window, so they never take focus or remote-control
input. What is shown:
  - a status change published with common.set_status() (searching, found, not found...),
  - a message sent with common.notify() while a video is playing,
each for a few seconds; the same busy step (a changing percentage) at most once per 15 s.
Away from the video (menus), notify() still uses Kodi's own notification."""
import re
import threading
import time

import xbmc
import xbmcgui

from .common import get_status, setting_bool, log

SETTLE = 0.8          # wait for the status to settle (coalesces rapid updates)
BUSY_REPEAT = 15      # same busy step: at most once per 15 s
YELLOW = 'FFFFD400'
RED = 'FFFF5A4F'
BLACK = 'FF000000'


def _key(text):
    return re.sub(r'[\d٠-٩.,%٪+\-]+', '', text or '').strip()


class Badge(object):
    def __init__(self, monitor):
        self.monitor = monitor
        self._stop = False
        self.win = None
        self.ctrls = None       # (outline labels..., front label)
        self.until = 0.0

    # ---- drawing -------------------------------------------------------------------
    def _build(self):
        self.win = xbmcgui.Window(12005)
        try:
            ww, wh = self.win.getWidth(), self.win.getHeight()
        except Exception:
            ww, wh = 1920, 1080
        k = ww / 1920.0
        w, h = int(1100 * k), int(60 * k)
        x, y = ww - w - int(50 * k), int(36 * k)
        d = max(2, int(round(3 * k)))
        align = 0x00000001 | 0x00000004        # right, vertically centred
        ctrls = []
        for dx, dy in ((-d, 0), (d, 0), (0, -d), (0, d), (-d, -d), (d, d), (-d, d), (d, -d)):
            ctrls.append(xbmcgui.ControlLabel(x + dx, y + dy, w, h, '', font='font13',
                                              textColor=BLACK, alignment=align))
        self.front = xbmcgui.ControlLabel(x, y, w, h, '', font='font13',
                                          textColor=YELLOW, alignment=align)
        self.front_err = xbmcgui.ControlLabel(x, y, w, h, '', font='font13',
                                              textColor=RED, alignment=align)
        ctrls += [self.front, self.front_err]
        self.win.addControls(ctrls)
        self.ctrls = ctrls
        self._visible(False)

    def _visible(self, v, err=False):
        for c in self.ctrls or ():
            c.setVisible(v)
        if v and self.ctrls:
            self.front.setVisible(not err)
            self.front_err.setVisible(err)

    def _remove(self):
        if self.win and self.ctrls:
            try:
                self.win.removeControls(list(self.ctrls))
            except Exception:
                pass
        self.ctrls = None

    def _show(self, text, state, seconds):
        if self.ctrls is None:
            self._build()
        label = '[B]%s[/B]' % text
        for c in self.ctrls:
            c.setLabel(label)
        self._visible(True, err=state == 'err')
        self.until = time.time() + seconds

    # ---- loop ----------------------------------------------------------------------
    def run(self):
        seen = None             # (text, state) last handled
        pending = None          # (text, state, since)
        last_key, last_key_at = None, 0.0
        last_toast = ''
        home = xbmcgui.Window(10000)
        while not self.monitor.abortRequested() and not self._stop:
            try:
                playing = xbmc.getCondVisibility('Player.HasVideo') and \
                    xbmc.getCondVisibility('Window.IsActive(fullscreenvideo)')
                if not setting_bool('show_badge', True) or not playing:
                    if self.ctrls:
                        self._remove()
                    seen = pending = None
                    last_key = None
                    self.monitor.waitForAbort(1)
                    continue
                now = time.time()
                # a notify() message (sent from any Najd process)
                toast = home.getProperty('NajdSubs.Toast')
                if toast and toast != last_toast:
                    last_toast = toast
                    try:
                        stamp, secs, msg = toast.split('|', 2)
                        if now - float(stamp) < 3:
                            self._show(msg, 'ok', float(secs))
                            last_key, last_key_at = _key(msg) + '|ok', now
                    except ValueError:
                        pass
                # a status change
                text, state = get_status()
                cur = (text, state)
                if cur != seen:
                    seen = cur
                    pending = (text, state, now) if text else None
                if pending and now - pending[2] >= SETTLE:
                    text, state, _ = pending
                    pending = None
                    key = _key(text) + '|' + state
                    if not (key == last_key and now - last_key_at < BUSY_REPEAT):
                        self._show(text, state, 6 if state == 'err' else (4 if state == 'busy' else 5))
                        last_key, last_key_at = key, now
                if self.ctrls and self.until and now > self.until:
                    self._visible(False)
                    self.until = 0
            except Exception as e:
                log('status overlay: %s' % e)
                self._remove()
                self.monitor.waitForAbort(3)
                continue
            self.monitor.waitForAbort(0.3)
        self._remove()

    def start(self):
        threading.Thread(target=self.run, daemon=True).start()

    def stop(self):
        self._stop = True
