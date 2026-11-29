# -*- coding: utf-8 -*-
"""The «واجهة نجد» window. Data comes from resources.lib.data; this file only shows it and reacts to the remote."""
import threading

import xbmc
import xbmcgui

from resources.lib import data as D

TABS, APPS, PLAY, ADD, SIDE, ROWS, COLUMN = 9000, 200, 301, 302, 400, (501, 502, 503), 50
MOVES = (1, 2, 3, 4)
BACK = (9, 10, 92, 247)


def listitem(it):
    li = xbmcgui.ListItem(it.get('label', ''), it.get('label2', ''))
    art = dict(it.get('art') or {})
    if art.get('icon') and not art.get('thumb'):
        art['thumb'] = art['icon']
    li.setArt(art)
    if it.get('progress'):
        li.setProperty('progress', str(it['progress']))
    return li


class HomeWindow(xbmcgui.WindowXML):
    def __init__(self, *args, **kwargs):
        xbmcgui.WindowXML.__init__(self, *args)
        self.src = kwargs['sources']
        self.rotate = int(kwargs.get('rotate', 10))
        self.tab = 0
        self.page = None
        self.hero = 0
        self.closing = False
        self._gen = 0
        self._lock = threading.Lock()

    # ---------- life cycle ----------
    def onInit(self):
        tabs = self.getControl(TABS)
        tabs.reset()
        tabs.addItems([xbmcgui.ListItem(t) for _k, t in D.TABS])
        tabs.selectItem(self.tab)
        if self.page is None:
            self.load(D.TABS[self.tab][0])
        threading.Thread(target=self._rotate_loop, daemon=True).start()

    def close(self):
        self.closing = True
        xbmcgui.WindowXML.close(self)

    # ---------- loading ----------
    def load(self, key, text=None):
        self._gen += 1
        gen = self._gen
        self.setProperty('Najd.Loading', 'true')
        self.setProperty('Najd.Empty', '')

        def work():
            try:
                page = D.search_page(self.src, text) if text else D.page(self.src, key)
            except Exception as exc:
                xbmc.log('[NajdHome] load %s failed: %s' % (key, exc), xbmc.LOGERROR)
                page = {'apps_title': '', 'apps': [], 'hero': [], 'rows': [], 'empty': 'تعذّر التحميل'}
            if gen == self._gen and not self.closing:       # a newer tab was chosen meanwhile
                self.show(page)
        threading.Thread(target=work, daemon=True).start()

    def show(self, page):
        with self._lock:
            self.page = page
            self.hero = 0
            self.setProperty('Najd.Apps.Title', page['apps_title'] if page['apps'] else '')
            self._fill(APPS, page['apps'])
            self._fill(SIDE, page['hero'][1:3])
            for n, cid in enumerate(ROWS):
                title, items = page['rows'][n] if n < len(page['rows']) else ('', [])
                self.setProperty('Najd.Row%d.Title' % n, title)
                self._fill(cid, items)
            self._set_hero()
            self.setProperty('Najd.Empty', page.get('empty', ''))
            self.setProperty('Najd.Loading', '')

    def _fill(self, cid, items):
        try:
            lst = self.getControl(cid)
        except RuntimeError:
            return
        lst.reset()
        lst.addItems([listitem(i) for i in items])

    def _set_hero(self):
        heroes = self.page['hero'] if self.page else []
        it = heroes[self.hero % len(heroes)] if heroes else {}
        art = it.get('art', {})
        self.setProperty('Najd.Hero.Title', it.get('label', ''))
        self.setProperty('Najd.Hero.Fanart', art.get('fanart', '') or art.get('landscape', ''))
        self.setProperty('Najd.Hero.Genre', it.get('genre', ''))
        self.setProperty('Najd.Hero.Meta', it.get('meta', ''))
        self.setProperty('Najd.Hero.Plot', it.get('plot', ''))
        self.setProperty('Najd.Hero.Added', '')

    def _rotate_loop(self):
        mon = xbmc.Monitor()
        while not self.closing and not mon.abortRequested():
            if mon.waitForAbort(max(4, self.rotate)):
                return
            focus = self.getFocusId()
            heroes = (self.page or {}).get('hero') or []
            if len(heroes) > 1 and focus not in (PLAY, ADD) and self.rotate > 0 and not self.closing:
                with self._lock:
                    self.hero = (self.hero + 1) % len(heroes)
                    self._set_hero()
                    nxt = [heroes[(self.hero + k) % len(heroes)] for k in (1, 2)]
                    self._fill(SIDE, nxt)

    # ---------- input ----------
    def onAction(self, action):
        aid = action.getId()
        focus = self.getFocusId()
        if aid in BACK:
            if focus != TABS:
                return self.setFocusId(TABS)
            return self.close()
        if focus == TABS and aid in (1, 2):
            pos = self.getControl(TABS).getSelectedPosition()
            if pos != self.tab and pos >= 0:
                self.tab = pos
                key = D.TABS[pos][0]
                if key != 'search':
                    self.load(key)
                else:
                    self.show(D.page(self.src, 'search'))

    def onClick(self, cid):
        if cid == TABS:
            key = D.TABS[self.getControl(TABS).getSelectedPosition()][0]
            if key == 'search':
                text = xbmcgui.Dialog().input('بحث')
                if text:
                    self.load('search', text)
            else:
                self.setFocusId(APPS if (self.page or {}).get('apps') else PLAY)
            return
        if cid == PLAY:
            heroes = (self.page or {}).get('hero') or []
            if heroes:
                self.open(heroes[self.hero % len(heroes)])
            return
        if cid == ADD:
            heroes = (self.page or {}).get('hero') or []
            if heroes and self.favourite(heroes[self.hero % len(heroes)]):
                self.setProperty('Najd.Hero.Added', 'أُضيف إلى المفضلة ✓')
            return
        items = None
        if cid == APPS:
            items = (self.page or {}).get('apps')
        elif cid == SIDE:
            items = ((self.page or {}).get('hero') or [])[1:3]
        elif cid in ROWS:
            n = ROWS.index(cid)
            rows = (self.page or {}).get('rows') or []
            items = rows[n][1] if n < len(rows) else None
        if items:
            pos = self.getControl(cid).getSelectedPosition()
            if 0 <= pos < len(items):
                self.open(items[pos])

    # ---------- actions ----------
    def open(self, it):
        kind, value = it.get('action', ('', ''))
        if kind in ('movieid', 'episodeid'):
            self.src.k.rpc('Player.Open', {'item': {kind: value}, 'options': {'resume': True}})
        elif kind == 'play' and value:
            xbmc.executebuiltin('PlayMedia("%s")' % value)
        elif kind == 'folder' and value:
            xbmc.executebuiltin('ActivateWindow(Videos,"%s",return)' % value)
        elif kind == 'builtin':
            if value == 'close':
                return self.close()
            xbmc.executebuiltin(value)

    def favourite(self, it):
        kind, value = it.get('action', ('', ''))
        art = it.get('art', {})
        thumb = art.get('poster') or art.get('thumb') or art.get('fanart') or ''
        if kind == 'folder':
            params = {'title': it['label'], 'type': 'window', 'window': 'videos', 'windowparameter': value,
                      'thumbnail': thumb}
        elif kind == 'play':
            params = {'title': it['label'], 'type': 'media', 'path': value, 'thumbnail': thumb}
        else:
            return False
        return self.src.k.rpc('Favourites.AddFavourite', params) is not None
