# -*- coding: utf-8 -*-
"""The «واجهة نجد» window. Data comes from resources.lib.data; this file only shows it and reacts to the remote."""
import threading

import xbmc
import xbmcgui

from resources.lib import data as D

TABS, APPS, PLAY, ADD, SIDE, ROWS, COLUMN, ACCOUNT = 9000, 200, 301, 302, 400, (501, 502, 503), 50, 9100
MOVES = (1, 2, 3, 4)
BACK = (9, 10, 92, 247)
MENU = (117, 101)          # context menu / long press
MEDIA = 'special://home/addons/script.najd.home/resources/skins/Default/media/'   # Kodi dialogs need full paths


def listitem(it, dark=False, dialog=False):
    li = xbmcgui.ListItem(it.get('label', ''), it.get('label2', ''))
    art = dict(it.get('art') or {})
    if art.get('icon', '').startswith('g_'):          # Najd glyph: white on glass at night, dark on white by day
        art['icon'] = (MEDIA + 'i_' if dialog else 'i_' if dark else 'd_') + art['icon'][2:] + '.png'
        li.setProperty('glyph', 'true')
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
        self.dark = bool(kwargs.get('dark'))
        self.on_look = kwargs.get('on_look')         # callback: switch day/evening look -> reopen
        self.reopen = False
        self._select_app = None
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
    def load(self, key, text=None, quiet=False):
        self._gen += 1
        gen = self._gen
        if not quiet:                                     # content slides out ... (quiet: keep focus where it is)
            self.setProperty('Najd.Loading', 'true')
            self.setProperty('Najd.Anim', '')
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
            if self._select_app is not None:
                self.getControl(APPS).selectItem(self._select_app)
                self._select_app = None
            self._fill(SIDE, page['hero'][1:3])
            for n, cid in enumerate(ROWS):
                title, items = page['rows'][n] if n < len(page['rows']) else ('', [])
                self.setProperty('Najd.Row%d.Title' % n, title)
                self._fill(cid, items)
            self._set_hero()
            self.setProperty('Najd.Empty', page.get('empty', ''))
            self.setProperty('Najd.Loading', '')
            self.setProperty('Najd.Anim', 'in')               # ... and back in with the new tab
            # the column was hidden while loading: give focus back if it had none
            if self.getFocusId() not in (TABS, ACCOUNT, APPS, PLAY, ADD, SIDE) + ROWS:
                target = APPS if page['apps'] else PLAY if page['hero'] else ROWS[0]
                xbmc.sleep(60)
                self.setFocusId(target)

    def _fill(self, cid, items):
        try:
            lst = self.getControl(cid)
        except RuntimeError:
            return
        lst.reset()
        lst.addItems([listitem(i, self.dark) for i in items])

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
        # replay the text animation for the new featured item
        self.setProperty('Najd.HeroAnim', '')
        threading.Timer(0.12, lambda: self.closing or self.setProperty('Najd.HeroAnim', 'in')).start()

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
        if aid in MENU and focus == APPS:
            return self.app_menu()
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
        if cid == ACCOUNT:
            return self.account()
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
        if kind == 'add':
            return self.pick_apps()
        if kind in ('movieid', 'episodeid'):
            self.src.k.rpc('Player.Open', {'item': {kind: value}, 'options': {'resume': True}})
        elif kind == 'play' and value:
            xbmc.executebuiltin('PlayMedia("%s")' % value)
        elif kind == 'folder' and value:
            xbmc.executebuiltin('ActivateWindow(Videos,"%s",return)' % value)
        elif kind == 'builtin':
            if value == 'close':
                return self.close()
            if value == 'account':
                return self.account()
            if value == 'look':
                self.reopen = True
                if self.on_look:
                    self.on_look()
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

    # ---------- my apps ----------
    def _tab_key(self):
        return D.TABS[self.tab][0]

    def pick_apps(self):
        """The «+» tile: tick the apps to show in «تطبيقاتي» (kept in their order, new ones at the end)."""
        mine = self.src.my_app_ids()
        tiles = self.src.apps(builtins=True)
        tiles.sort(key=lambda t: (t['id'] not in mine, mine.index(t['id']) if t['id'] in mine else 0))
        items = [listitem(t, dialog=True) for t in tiles]
        pre = [n for n, t in enumerate(tiles) if t['id'] in mine]
        sel = xbmcgui.Dialog().multiselect('اختر تطبيقاتك', items, preselect=pre, useDetails=True)
        if sel is None:
            return
        chosen = [tiles[n]['id'] for n in sel]
        ids = [i for i in mine if i in chosen] + [i for i in chosen if i not in mine]
        self.src.save_apps(ids)
        self._select_app = len(ids)                     # stay on the «+» tile
        self.load(self._tab_key(), quiet=True)

    def app_menu(self):
        pos = self.getControl(APPS).getSelectedPosition()
        apps = (self.page or {}).get('apps') or []
        if not 0 <= pos < len(apps) or not apps[pos].get('id'):
            return
        it = apps[pos]
        mine = self.src.my_app_ids()
        if self._tab_key() == 'home':
            opts = ['تحريك لليمين', 'تحريك لليسار', 'إزالة من تطبيقاتي', 'اختيار تطبيقاتي…']
            n = xbmcgui.Dialog().contextmenu(opts)
            if n in (0, 1):
                self.src.save_apps(D.move(mine, it['id'], 1 if n == 0 else -1))
            elif n == 2:
                self.src.save_apps([i for i in mine if i != it['id']])
            elif n == 3:
                return self.pick_apps()
            else:
                return
            self.load('home', quiet=True)
            if n in (0, 1):
                self._select_app = max(0, pos + (1 if n == 0 else -1))     # follow the moved app
        elif it['id'] not in mine:
            if xbmcgui.Dialog().contextmenu(['إضافة إلى تطبيقاتي']) == 0:
                self.src.save_apps(mine + [it['id']])
                xbmcgui.Dialog().notification('واجهة نجد', 'أُضيف «%s» إلى تطبيقاتي' % it['label'], time=2500)

    # ---------- account ----------
    def account(self):
        """Kodi profiles: switch, manage, log off."""
        res = self.src.k.rpc('Profiles.GetProfiles', {'properties': ['thumbnail', 'lockmode']}) or {}
        cur = (self.src.k.rpc('Profiles.GetCurrentProfile') or {}).get('label', '')
        items, acts = [], []
        for p in res.get('profiles', []):
            li = xbmcgui.ListItem(p['label'], 'الحساب الحالي' if p['label'] == cur else 'تبديل لهذا الحساب')
            li.setArt({'icon': p.get('thumbnail') or MEDIA + 'i_user.png', 'thumb': p.get('thumbnail') or MEDIA + 'i_user.png'})
            items.append(li)
            acts.append(('load', p['label']))
        for label, sub, act in (('إدارة الحسابات', 'إضافة حساب أو تعديله (إعدادات كودي)', ('builtin', 'ActivateWindow(Profiles)')),
                                ('تسجيل الخروج', 'الرجوع لشاشة اختيار الحساب', ('builtin', 'System.LogOff'))):
            li = xbmcgui.ListItem(label, sub)
            li.setArt({'icon': MEDIA + 'i_gear.png', 'thumb': MEDIA + 'i_gear.png'})
            items.append(li)
            acts.append(act)
        n = xbmcgui.Dialog().select('الحساب: %s' % cur, items, useDetails=True)
        if n < 0:
            return
        kind, value = acts[n]
        if kind == 'load':
            if value != cur:
                self.src.k.rpc('Profiles.LoadProfile', {'profile': value, 'prompt': True})
        else:
            if value == 'System.LogOff':
                self.close()
            xbmc.executebuiltin(value)
