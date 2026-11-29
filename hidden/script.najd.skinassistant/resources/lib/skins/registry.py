# -*- coding: utf-8 -*-
"""Pick the adapter for the running skin. To support a new skin, add a subclass and a rule here."""
import os

from resources.lib.skins.arctic_fuse import ArcticFuse3, ArcticFuseClassic
from resources.lib.skins.base import SkinAdapter, SkinVariablesSkin

RULES = (
    (lambda sid: sid == 'skin.arctic.fuse.3', ArcticFuse3),
    (lambda sid: sid in ('skin.arctic.fuse', 'skin.arctic.fuse.2'), ArcticFuseClassic),
)


def adapter_for(kodi, skin_id):
    for match, cls in RULES:
        if match(skin_id):
            return cls(kodi, skin_id)
    probe = SkinAdapter(kodi, skin_id)
    # any other skin built on skinvariables menus still gets the menu/widget tools
    if os.path.isdir(os.path.join(probe.path, 'shortcuts')) and any(
            f.startswith('skinvariables-shortcut-') for f in os.listdir(os.path.join(probe.path, 'shortcuts'))):
        return SkinVariablesSkin(kodi, skin_id)
    return probe


def detect(kodi):
    return adapter_for(kodi, kodi.skin_id())
