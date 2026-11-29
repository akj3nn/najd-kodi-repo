# -*- coding: utf-8 -*-
"""Najd Stats background service: logs how long each video is actually watched.

Only time where the playback position really moves forward counts, so pauses, menus
and seeking do not inflate the totals. The row is written when playback starts and
updated every minute, so nothing is lost if Kodi is closed in the middle of a film."""
import threading
import time

import xbmc
import xbmcaddon
import xbmcvfs

from resources.lib.db import Store
from resources.lib.library import playing_item

ADDON = xbmcaddon.Addon()
TICK = 2.0          # seconds between position samples
FLUSH = 60.0        # seconds between writes to the database


def _setting_int(key, default):
    try:
        return int(ADDON.getSetting(key) or default)
    except ValueError:
        return default


class Tracker(xbmc.Player):
    def __init__(self, store):
        super(Tracker, self).__init__()
        self.store = store
        self.sid = None
        self.info = None
        self.watched = 0.0
        self.last_pos = None
        self.last_flush = 0.0
        self.total = 0.0
        self.lock = threading.RLock()  # player callbacks run on another thread than sample()

    # ---- player callbacks ----
    def onAVStarted(self):
        with self.lock:
            self._start()

    def _start(self):
        self._finish()
        if not self.isPlayingVideo():
            return
        if ADDON.getSetting('enabled') == 'false':
            return
        info = playing_item()
        if not info:
            return
        if info['mediatype'] == 'other' and ADDON.getSetting('log_other') == 'false':
            return
        try:
            self.total = self.getTotalTime() or float(info.get('runtime') or 0)
        except RuntimeError:
            self.total = float(info.get('runtime') or 0)
        if self.total and self.total < 60 * _setting_int('min_length_min', 5):
            return      # trailers, clips, theme videos
        self.info = info
        self.sid = self.store.open_session(info, time.time())
        self.watched = 0.0
        self.last_pos = self._pos()
        self.last_flush = time.time()

    def onPlayBackStopped(self):
        self._finish()

    def onPlayBackEnded(self):
        self._finish(ended=True)

    def onPlayBackError(self):
        self._finish()

    # ---- sampling ----
    def _pos(self):
        try:
            return self.getTime() if self.isPlayingVideo() else None
        except RuntimeError:
            return None

    def sample(self):
        with self.lock:
            self._sample()

    def _sample(self):
        if self.sid is None:
            return
        pos = self._pos()
        if pos is not None and self.last_pos is not None:
            step = pos - self.last_pos
            # normal playback moves about TICK seconds per sample; bigger jumps are
            # seeks or fast-forward, negative ones rewinds: neither is watching time
            if 0 < step <= TICK * 2.5:
                self.watched += step
        if pos is not None:
            self.last_pos = pos
        if time.time() - self.last_flush >= FLUSH:
            self.store.update_session(self.sid, time.time(), self.watched)
            self.last_flush = time.time()

    def _finish(self, ended=False):
        with self.lock:
            self._close(ended)

    def _close(self, ended):
        if self.sid is None:
            return
        self._sample()
        pos = self.last_pos or 0
        finished = ended or (self.total > 0 and pos >= self.total * 0.9)
        if self.watched < _setting_int('min_watch_sec', 60):
            self.store.drop(self.sid)
        else:
            self.store.update_session(self.sid, time.time(), self.watched, finished)
        self.sid = None
        self.info = None
        self.last_pos = None


def main():
    store = Store(xbmcvfs.translatePath(ADDON.getAddonInfo('profile')))
    monitor = xbmc.Monitor()
    tracker = Tracker(store)
    while not monitor.abortRequested():
        if monitor.waitForAbort(TICK):
            break
        try:
            tracker.sample()
        except Exception as exc:
            xbmc.log('[NajdStats] sample failed: %s' % exc, xbmc.LOGWARNING)
    try:
        tracker._finish()
    except Exception:
        pass


if __name__ == '__main__':
    main()
