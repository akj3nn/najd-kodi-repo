# -*- coding: utf-8 -*-
"""The Kodi window: a section list on the right, a content list, and a details panel. RTL, remote-friendly."""
import threading

import xbmc
import xbmcgui

from resources.lib.ui.controller import SECTIONS, Controller
from resources.lib.ui.dialogs import Dialogs

SECTION_LIST, CONTENT_LIST = 100, 200
ACTION_LEFT, ACTION_RIGHT, ACTION_UP, ACTION_DOWN = 1, 2, 3, 4
ACTION_SELECT, ACTION_BACK, ACTION_PREV_MENU, ACTION_NAV_BACK = 7, 10, 9, 92
ACTION_CONTEXT, ACTION_MENU = 117, 163
MOVES = (ACTION_UP, ACTION_DOWN, 5, 6, 104, 105, 106, 107)      # incl. page up/down & mouse wheel
CLOSE_ACTIONS = (ACTION_PREV_MENU, ACTION_BACK, ACTION_NAV_BACK, 247)


class AssistantWindow(xbmcgui.WindowXMLDialog):
    def __init__(self, *args, **kwargs):
        super(AssistantWindow, self).__init__(*args, **kwargs)
        self.ctx = kwargs['ctx']
        self.addon = kwargs['addon']
        self.c = Controller(self.ctx, Dialogs(self.addon.getAddonInfo('icon')), self,
                            self.addon.getAddonInfo('path'))
        self.rows = []
        self.busy = False
        self.closing = False
        self._shown_section = -1

    # ---------- life cycle ----------
    def onInit(self):
        skin = self.ctx.skin
        kv = self.ctx.kodi.kodi_version()
        self.setProperty('Najd.Skin', '%s %s  •  Kodi %s' % (skin.name, skin.version, kv['major'] or ''))
        sl = self.getControl(SECTION_LIST)
        sl.reset()
        for key, title, icon, _cls in SECTIONS:
            li = xbmcgui.ListItem(title)
            li.setArt({'icon': icon})
            li.setProperty('key', key)
            sl.addItem(li)
        sl.selectItem(self.c.section)
        self.refresh()
        self.setFocusId(SECTION_LIST)

    # ---------- host interface used by the controller ----------
    def refresh(self):
        if self.closing:
            return
        v = self.c.view
        self.setProperty('Najd.Title', v.title)
        self.setProperty('Najd.Hint', v.hint)
        self.setProperty('Najd.Depth', str(len(self.c.stacks.get(SECTIONS[self.c.section][0], []))))
        try:
            sl = self.getControl(SECTION_LIST)
            if sl.getSelectedPosition() != self.c.section:
                sl.selectItem(self.c.section)
        except RuntimeError:
            pass
        self.rows = self.c.rows()
        lst = self.getControl(CONTENT_LIST)
        keep = lst.getSelectedPosition() if self._shown_section == id(v) else 0
        self._shown_section = id(v)
        items = []
        for r in self.rows:
            li = xbmcgui.ListItem(r.label, r.label2)
            li.setArt({'icon': r.icon or 'g_info.png'})
            li.setProperty('desc', r.desc or '')
            li.setProperty('color', r.color or 'FFFFFFFF')
            # Kodi does not evaluate infolabels in <textcolor>: colour the second label with a tag instead
            col = (r.color or 'C8C8D4EA').lower()
            li.setProperty('label2c', '[COLOR %s]%s[/COLOR]' % (col, r.label2) if r.label2 else '')
            li.setProperty('kind', r.kind)
            items.append(li)
        lst.reset()
        lst.addItems(items)
        if items:
            pos = max(0, min(keep, len(items) - 1))
            while pos < len(items) - 1 and self.rows[pos].kind == 'header':
                pos += 1
            lst.selectItem(pos)
        self.setProperty('Najd.Empty', '' if items else 'true')

    def close(self):
        self.closing = True
        xbmcgui.WindowXMLDialog.close(self)

    def open_settings(self):
        self.addon.openSettings()

    def run_async(self, text, work, done):
        """Run `work(progress)` off the GUI thread, then `done(result)`. One job at a time."""
        if self.busy:
            return
        self.busy = True
        self.setProperty('Najd.Busy', 'true')
        self.setProperty('Najd.BusyText', text)
        self.setProperty('Najd.Progress', '')

        def progress(n, total, name=''):
            self.setProperty('Najd.Progress', '%d / %d  %s' % (n + 1, total, name or ''))
            return self.closing or xbmc.Monitor().abortRequested()

        def job():
            result = None
            try:
                result = work(progress)
            except Exception as exc:
                import traceback
                self.ctx.kodi.log_error('job failed: %s\n%s' % (exc, traceback.format_exc()))
                xbmcgui.Dialog().notification('مساعد سكن نجد', 'تعذّر إكمال العملية: %s' % exc,
                                              xbmcgui.NOTIFICATION_ERROR, 5000)
            finally:
                self.busy = False
                self.setProperty('Najd.Busy', '')
            if result is not None and not self.closing:
                try:
                    done(result)
                except Exception as exc:
                    self.ctx.kodi.log_error('job callback failed: %s' % exc)
        t = threading.Thread(target=job)
        t.daemon = True
        t.start()

    # ---------- input ----------
    def _focused_section_moved(self):
        pos = self.getControl(SECTION_LIST).getSelectedPosition()
        if pos >= 0 and pos != self.c.section:
            self.c.open_section(pos)

    def onAction(self, action):
        aid = action.getId()
        focus = self.getFocusId()
        if aid in CLOSE_ACTIONS:
            if self.busy:
                return
            if focus == CONTENT_LIST:
                if not self.c.back():
                    self.setFocusId(SECTION_LIST)
                return
            if self.c.can_close():
                self.close()
            return
        if focus == SECTION_LIST and aid in MOVES:
            self._focused_section_moved()
        elif focus == CONTENT_LIST and aid in (ACTION_UP, ACTION_DOWN):
            self._skip_header(-1 if aid == ACTION_UP else 1)
        elif focus == CONTENT_LIST and aid in (ACTION_CONTEXT, ACTION_MENU):
            self._click_content()

    def onClick(self, control_id):
        if self.busy:
            return
        if control_id == SECTION_LIST:
            self._focused_section_moved()
            if self.rows:
                self.setFocusId(CONTENT_LIST)
        elif control_id == CONTENT_LIST:
            self._click_content()

    def _skip_header(self, step):
        """Section headers are not actionable: move the remote's focus past them."""
        lst = self.getControl(CONTENT_LIST)
        pos = lst.getSelectedPosition()
        n = len(self.rows)
        nxt = pos
        while 0 <= nxt < n and self.rows[nxt].kind == 'header':
            nxt += step
        if not 0 <= nxt < n:              # header at the very top/bottom: step the other way
            nxt = pos
            while 0 <= nxt < n and self.rows[nxt].kind == 'header':
                nxt -= step
        if 0 <= nxt < n and nxt != pos:
            lst.selectItem(nxt)

    def _click_content(self):
        if self.busy:
            return
        pos = self.getControl(CONTENT_LIST).getSelectedPosition()
        if 0 <= pos < len(self.rows):
            self.c.click(self.rows[pos])


def open_window(ctx, addon, section=None):
    w = AssistantWindow('najd-skinassistant.xml', addon.getAddonInfo('path'), 'Default', '1080i',
                        ctx=ctx, addon=addon)
    if section == 'doctor':
        from resources.lib.ui.doctor import DoctorView
        w.c.view                                  # the dashboard's stack
        w.c.stacks[SECTIONS[0][0]].append(DoctorView(w.c))
    elif section:
        for i, s in enumerate(SECTIONS):
            if s[0] == section:
                w.c.section = i
    w.doModal()
    after = w.c.after_close
    del w
    if after == 'studio':
        from resources.lib.ui.studio import open_studio
        open_studio(ctx, addon, Dialogs(addon.getAddonInfo('icon')))
