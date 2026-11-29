# -*- coding: utf-8 -*-
"""Everything an engine needs, created once per run."""
import os

from resources.lib.core.backup import BackupManager
from resources.lib.core.changelog import ChangeLog

ADDON_ID = 'script.najd.skinassistant'


class Context(object):
    def __init__(self, kodi, profile_dir, settings=None):
        self.kodi = kodi
        self.profile = profile_dir
        self.settings = settings or {}
        if not os.path.isdir(profile_dir):
            os.makedirs(profile_dir)
        self.backups = BackupManager(os.path.join(profile_dir, 'backups'),
                                     keep=int(self.settings.get('backup_keep') or 30))
        self.changes = ChangeLog(os.path.join(profile_dir, 'changes.jsonl'))
        self._skin = None

    def path(self, *parts):
        return os.path.join(self.profile, *parts)

    @property
    def skin(self):
        if self._skin is None:
            from resources.lib.skins.registry import detect
            from resources.lib.ux.skinstrings import SkinStrings
            self._skin = detect(self.kodi)
            self.kodi.skin_strings = SkinStrings(self.kodi, self._skin.path)
        return self._skin

    def reset_skin(self):
        self._skin = None

    def setting(self, key, default=None):
        v = self.settings.get(key)
        return default if v in (None, '') else v
