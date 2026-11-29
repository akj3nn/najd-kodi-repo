# -*- coding: utf-8 -*-
"""The «صمم ثيمك» window: options on the left, the real Kodi home screen visible on the right.

Remote: up/down picks an option, left/right changes its value immediately, OK opens the full list of values,
Back asks whether to apply or cancel."""
import threading

import xbmc
import xbmcgui

from resources.lib.ux.studio import LIVE, ThemeStudio

LIST = 300
ACTION_LEFT, ACTION_RIGHT = 1, 2
ACTION_CONTEXT, ACTION_MENU = 117, 163
CLOSE_ACTIONS = (9, 10, 92, 247)


class StudioWindow(xbmcgui.WindowXMLDialog):
    def __init__(self, *args, **kwargs):
        xbmcgui.WindowXMLDialog.__init__(self, *args, **kwargs)
        self.ctx = kwargs['ctx']
        self.d = kwargs['dialogs']
        self.studio = ThemeStudio(self.ctx)
        self.rows = []
        self.closing = False
        self.result = None

    # ---------- rows ----------
    def build_rows(self):
        rows = []
        live = [o for o in self.studio.options if o.mode == LIVE]
        later = [o for o in self.studio.options if o.mode != LIVE]
        if live:
            rows.append(('header', 'يتغير مباشرة', None))
            rows += [('option', o.title, o) for o in live]
        if later:
            rows.append(('header', 'يُطبَّق عند «تطبيق»', None))
            rows += [('option', o.title, o) for o in later]
        rows.append(('header', 'حفظ', None))
        rows.append(('action', 'تطبيق التغييرات', 'apply'))
        rows.append(('action', 'تطبيق وحفظه كمظهر باسم…', 'save'))
        rows.append(('action', 'إخفاء اللوحة لحظات لرؤية الشاشة كاملة', 'peek'))
        rows.append(('action', 'إلغاء كل التغييرات', 'cancel'))
        return rows

    def refresh(self):
        if self.closing:
            return
        lst = self.getControl(LIST)
        pos = lst.getSelectedPosition()
        self.rows = self.build_rows()
        items = []
        for kind, label, data in self.rows:
            li = xbmcgui.ListItem(label)
            li.setProperty('kind', kind)
            if kind == 'option':
                pend = data.mode != LIVE and any(o is data for o, _p in self.studio.pending())
                li.setLabel2(data.label)
                li.setProperty('swatch', data.swatch or '')
                li.setProperty('thumb', data.thumb or '')
                li.setProperty('pending', 'true' if pend else '')
                li.setProperty('desc', '%s\n%s' % (data.desc, '◀ ▶ للتبديل  •  موافق لكل الخيارات (%d)' % len(data.values)))
            else:
                li.setProperty('desc', {'apply': 'يعتمد ما تراه الآن، ويطبّق الخيارات المؤجلة.',
                                        'save': 'يعتمد التغييرات ويحفظ المظهر كاملاً لترجع له من «مظاهري المحفوظة».',
                                        'peek': 'تختفي اللوحة 5 ثوانٍ لترى الرئيسية بالكامل.',
                                        'cancel': 'يرجع كل شيء كما كان عند فتح «صمم ثيمك».'}.get(data, ''))
            items.append(li)
        lst.reset()
        lst.addItems(items)
        if pos < 0 or pos >= len(items) or self.rows[pos][0] == 'header':
            pos = next((i for i, r in enumerate(self.rows) if r[0] != 'header'), 0)
        lst.selectItem(pos)
        self.setProperty('Najd.Changes', str(len(self.studio.session) + len(self.studio.pending())))

    # ---------- life cycle ----------
    def onInit(self):
        self.setProperty('Najd.Skin', self.ctx.skin.name)
        self.refresh()
        self.setFocusId(LIST)

    def current(self):
        pos = self.getControl(LIST).getSelectedPosition()
        return self.rows[pos] if 0 <= pos < len(self.rows) else (None, None, None)

    def onAction(self, action):
        aid = action.getId()
        if aid in CLOSE_ACTIONS:
            return self.leave()
        if self.getFocusId() != LIST:
            return
        kind, _label, data = self.current()
        if kind == 'header' and aid in (3, 4):
            self._skip_header(-1 if aid == 3 else 1)
        elif kind == 'option' and aid in (ACTION_LEFT, ACTION_RIGHT):
            # RTL: left moves forward through the values
            self.studio.step(data, 1 if aid == ACTION_LEFT else -1)
            self.refresh()
        elif kind == 'option' and aid in (ACTION_CONTEXT, ACTION_MENU):
            self.pick(data)

    def _skip_header(self, step):
        lst = self.getControl(LIST)
        pos = lst.getSelectedPosition()
        nxt = pos
        while 0 <= nxt < len(self.rows) and self.rows[nxt][0] == 'header':
            nxt += step
        if not 0 <= nxt < len(self.rows):
            nxt = pos
            while 0 <= nxt < len(self.rows) and self.rows[nxt][0] == 'header':
                nxt -= step
        if 0 <= nxt < len(self.rows):
            lst.selectItem(nxt)

    def onClick(self, control_id):
        if control_id != LIST:
            return
        kind, _label, data = self.current()
        if kind == 'option':
            self.pick(data)
        elif kind == 'action':
            getattr(self, 'do_' + data)()

    def pick(self, opt):
        options = [(v[0], '', v[3]) if v[3] else (v[0], '') for v in opt.values]
        n = self.d.select(opt.title, options, opt.index)
        if n >= 0:
            self.studio.choose(opt, n)
            self.refresh()

    # ---------- actions ----------
    def do_apply(self, then_close=True):
        res = self.studio.apply()
        self.result = res
        if res['summary']:
            self.d.notify('تم: %s' % '، '.join(res['summary'][:3]))
        if then_close:
            self.close_studio()
        return res

    def do_save(self):
        from resources.lib.ux.skinoptions import Looks
        import time
        name = self.d.input('اسم المظهر', time.strftime('مظهري %Y-%m-%d'))
        if not name:
            return
        self.do_apply(then_close=False)
        Looks(self.ctx).save(name)
        self.d.notify('حُفظ المظهر «%s»' % name)
        self.close_studio()

    def do_cancel(self):
        if not self.studio.dirty:
            return self.d.notify('لا توجد تغييرات')
        if self.d.yesno('إلغاء التغييرات', 'إرجاع كل شيء كما كان عند فتح «صمم ثيمك»؟'):
            n = self.studio.cancel()
            self.d.notify('أُرجع %d إعداد' % n)
            self.refresh()

    def do_peek(self):
        self.setProperty('Najd.Peek', 'true')

        def back():
            xbmc.Monitor().waitForAbort(5)
            if not self.closing:
                self.setProperty('Najd.Peek', '')
        t = threading.Thread(target=back)
        t.daemon = True
        t.start()

    def leave(self):
        if self.getProperty('Najd.Peek'):
            return self.setProperty('Najd.Peek', '')
        if not self.studio.dirty:
            return self.close_studio()
        n = self.d.select('صمم ثيمك', ['تطبيق التغييرات والخروج', 'إلغاء التغييرات والخروج', 'البقاء'])
        if n == 0:
            self.do_apply()
        elif n == 1:
            self.studio.cancel()
            self.close_studio()

    def close_studio(self):
        self.closing = True
        xbmcgui.WindowXMLDialog.close(self)


def open_studio(ctx, addon, dialogs):
    """Show the real home screen, then the designer panel over it. Applies the rebuild afterwards if needed."""
    if not ctx.kodi.cond('Window.IsActive(home)'):
        ctx.kodi.builtin('ActivateWindow(home)')
        ctx.kodi.wait(1.0)
    w = StudioWindow('najd-studio.xml', addon.getAddonInfo('path'), 'Default', '1080i', ctx=ctx, dialogs=dialogs)
    w.doModal()
    res = w.result
    del w
    if res and res.get('rebuild'):
        ctx.skin.rebuild_home()
    return res
