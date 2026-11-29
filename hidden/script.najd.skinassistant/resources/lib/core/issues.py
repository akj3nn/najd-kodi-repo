# -*- coding: utf-8 -*-
"""What a diagnostic check reports."""

CRITICAL, HIGH, MEDIUM, LOW, INFO = 'critical', 'high', 'medium', 'low', 'info'
SEVERITY_ORDER = {CRITICAL: 0, HIGH: 1, MEDIUM: 2, LOW: 3, INFO: 4}
SEVERITY_LABEL = {CRITICAL: 'حرج', HIGH: 'عالٍ', MEDIUM: 'متوسط', LOW: 'منخفض', INFO: 'ملاحظة'}
SEVERITY_COLOR = {CRITICAL: 'FFE5484D', HIGH: 'FFF08A3C', MEDIUM: 'FFE9B949', LOW: 'FF5A9BE0', INFO: 'FF8CA9B8'}


class Issue(object):
    """One problem found by the diagnostic engine.

    fix: id of a repair in repair.engine.FIXERS (None = manual only)
    fix_args: parameters for that repair
    auto_safe: True when the repair is safe to run without reviewing details
    """

    def __init__(self, code, category, severity, title, cause, solution,
                 fix=None, fix_args=None, auto_safe=False, detail=''):
        self.code = code
        self.category = category
        self.severity = severity
        self.title = title
        self.cause = cause
        self.solution = solution
        self.fix = fix
        self.fix_args = fix_args or {}
        self.auto_safe = auto_safe and bool(fix)
        self.detail = detail

    @property
    def key(self):
        return '%s|%s' % (self.code, sorted(self.fix_args.items()) if self.fix_args else self.detail)

    def to_dict(self):
        return dict(self.__dict__)

    @classmethod
    def from_dict(cls, d):
        i = cls.__new__(cls)
        i.__dict__.update(d)
        return i

    def __repr__(self):
        return '<Issue %s %s>' % (self.severity, self.code)


def sort_issues(issues):
    return sorted(issues, key=lambda i: (SEVERITY_ORDER.get(i.severity, 9), i.category, i.title))
