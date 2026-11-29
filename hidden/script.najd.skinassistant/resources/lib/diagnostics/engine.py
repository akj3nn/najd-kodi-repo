# -*- coding: utf-8 -*-
"""Runs the checks and keeps the last report."""
import json
import time

from resources.lib.core import safeio
from resources.lib.core.issues import Issue, sort_issues
from resources.lib.diagnostics import checks as C
from resources.lib.menus.model import Menu
from resources.lib.widgets.inspector import Inspector, collect


class Scan(object):
    """Shared, lazily-loaded state for one diagnostic run."""

    def __init__(self, ctx):
        self.ctx = ctx
        self.kodi = ctx.kodi
        self.skin = ctx.skin
        self.inspector = Inspector(ctx)
        self._menus = None
        self._widgets = None
        self.log_summary = None

    def menus(self):
        if self._menus is None:
            self._menus = [(ref, Menu(ref)) for ref in self.skin.menus()]
        return self._menus

    def widgets(self):
        if self._widgets is None:
            self._widgets = collect(self.skin)
        return self._widgets


class DiagnosticEngine(object):
    def __init__(self, ctx):
        self.ctx = ctx
        self.report_path = ctx.path('last_report.json')

    def run(self, only=None, progress=None):
        """Run checks (all, or the names in `only`). Returns sorted issues and saves the report."""
        scan = Scan(self.ctx)
        selected = [(n, f) for n, f in C.ALL_CHECKS if only is None or n in only]
        issues, failed = [], []
        for i, (name, func) in enumerate(selected):
            if progress and progress(i, len(selected), name):
                break
            try:
                issues.extend(func(scan))
            except Exception as exc:       # one broken check must not hide the others
                import traceback
                self.ctx.kodi.log_error('check %s failed: %s\n%s' % (name, exc, traceback.format_exc()))
                failed.append(name)
        seen, unique = set(), []
        for it in issues:
            if it.key not in seen:
                seen.add(it.key)
                unique.append(it)
        unique = sort_issues(unique)
        self.save(unique, failed, only)
        return unique

    def save(self, issues, failed, only):
        report = {'time': time.time(), 'skin': self.ctx.skin.id, 'partial': only is not None,
                  'failed_checks': failed, 'issues': [i.to_dict() for i in issues]}
        try:
            safeio.atomic_write(self.report_path, json.dumps(report, ensure_ascii=False), safeio.validate_json_text)
        except Exception as exc:
            self.ctx.kodi.log('could not save report: %s' % exc)

    def last(self):
        data, _err = safeio.read_json(self.report_path)
        if not isinstance(data, dict):
            return None
        data['issues'] = [Issue.from_dict(d) for d in data.get('issues', [])]
        return data
