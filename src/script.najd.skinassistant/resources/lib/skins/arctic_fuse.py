# -*- coding: utf-8 -*-
"""Arctic Fuse 1 / 2 / 3. Only names, titles and the main-menu model differ."""
import re

from resources.lib.skins.base import SkinVariablesSkin, load_json_list


class ArcticFuseClassic(SkinVariablesSkin):
    """Arctic Fuse 1 and 2 (checked on a running Kodi): the sections in the side bar are `sidemenu` (each with its
    own widgets); `homemenu` holds the tabs shown under a section, linked to it by `sidemenu_guid`."""
    family = 'arctic_fuse'
    family_title = 'Arctic Fuse'
    MAIN_MENU = 'sidemenu'
    TABS_MENU = 'homemenu'
    MENU_TITLES = {
        'sidemenu': 'الأقسام الرئيسية (الشريط الجانبي)',
        'homemenu': 'تبويبات الأقسام',
        'searchmenu': 'قائمة البحث',
        'powermainmenu': 'قائمة الطاقة',
        'options-tray': 'شريط الخيارات',
    }


class ArcticFuse3(SkinVariablesSkin):
    """Arctic Fuse 3: the main menu is `hubs`; each hub's submenu/widgets live in `<window>submenu`
    and `<window>widgets` files."""
    family = 'arctic_fuse_3'
    family_title = 'Arctic Fuse 3'
    MAIN_MENU = 'hubs'
    MENU_TITLES = {
        'hubs': 'الأقسام الرئيسية (Hubs)',
        'homewidgets': 'ودجات الرئيسية',
        'homesubmenu': 'القائمة الفرعية للرئيسية',
        'searchwidgets': 'ودجات البحث',
        'powermenu': 'قائمة الطاقة',
    }

    def hubs(self):
        ref = self.menu_ref('hubs')
        for p in (ref.user_path, ref.default_path):
            data, err = load_json_list(p)
            if data is not None:
                return data
        return []

    def menu_title(self, name):
        m = re.match(r'^(\d{4})(submenu|widgets)$', name)
        if m:
            hub = self.hub_for(m.group(1))
            label = self.kodi.localize(hub.get('label', '')) if hub else m.group(1)
            return '%s: %s' % ('ودجات' if m.group(2) == 'widgets' else 'قائمة فرعية', label)
        return SkinVariablesSkin.menu_title(self, name)

    def hub_for(self, window):
        for h in self.hubs():
            if str(h.get('window')) == str(window):
                return h
        return None

    def menus(self):
        refs = SkinVariablesSkin.menus(self)
        known = set(r.name for r in refs)
        # make sure every hub has its two files listed, even before the user edited them
        for h in self.hubs():
            w = str(h.get('window') or '')
            for suffix in ('submenu', 'widgets'):
                if w and (w + suffix) not in known:
                    refs.append(self.menu_ref(w + suffix))
        for r in refs:
            m = re.match(r'^(\d{4})', r.name)
            if m:
                r.hub = self.hub_for(m.group(1))
        refs.sort(key=lambda r: (not r.main, r.name[:4].isdigit(), r.kind != 'menu', r.name))
        return refs
