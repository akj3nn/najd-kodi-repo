# -*- coding: utf-8 -*-
"""Achievement ladders built from the summary in stats.py. No Kodi imports.

Each ladder has rising targets; every rung is one badge. Tiers colour the badge:
bronze -> silver -> gold -> diamond as the target grows."""

from resources.lib.stats import count

TIERS = ('bronze', 'silver', 'gold', 'diamond')
TIER_NAMES = {'bronze': 'برونزي', 'silver': 'فضي', 'gold': 'ذهبي', 'diamond': 'ماسي'}

# (key, icon, title, description for a target, value getter, targets)
LADDERS = [
    ('movies', 'film', 'عاشق الأفلام', lambda t: 'شاهد ' + count(t, 'فيلم', 'فيلمين', 'أفلام', 'فيلماً'),
     lambda s: s['movies_watched'], (1, 10, 50, 100, 250, 500, 1000)),
    ('hours', 'clock', 'وقت الشاشة', lambda t: 'اقضِ ' + count(t, 'ساعة', 'ساعتين', 'ساعات', 'ساعة') + ' في المشاهدة',
     lambda s: int(s['hours_total']), (10, 50, 100, 250, 500, 1000, 2500)),
    ('episodes', 'tv', 'مدمن الحلقات', lambda t: 'شاهد ' + count(t, 'حلقة', 'حلقتين', 'حلقات', 'حلقة'),
     lambda s: s['episodes_watched'], (10, 100, 250, 500, 1000, 2500)),
    ('completed', 'check', 'حتى النهاية', lambda t: 'أكمل ' + count(t, 'مسلسل', 'مسلسلين', 'مسلسلات', 'مسلسلاً') + ' حتى آخر حلقة',
     lambda s: s['shows_completed'], (1, 5, 10, 25, 50)),
    ('streak', 'flame', 'سلسلة متواصلة', lambda t: 'شاهد يومياً لمدة ' + count(t, 'يوم', 'يومين', 'أيام', 'يوماً') + ' دون انقطاع',
     lambda s: s['streak']['longest'], (3, 7, 14, 30, 60, 100)),
    ('active', 'calendar', 'مشاهد منتظم', lambda t: 'سجّل مشاهدة في ' + count(t, 'يوم', 'يومين', 'أيام', 'يوماً'),
     lambda s: s['active_days'], (10, 30, 100, 200, 365)),
    ('marathon', 'popcorn', 'ماراثون', lambda t: 'شاهد ' + count(t, 'ساعة', 'ساعتين', 'ساعات', 'ساعة') + ' في يوم واحد',
     lambda s: int(s['best_day_hours']), (4, 6, 8, 12)),
    ('night', 'moon', 'سهران', lambda t: 'ابدأ المشاهدة بعد منتصف الليل في ' + count(t, 'ليلة', 'ليلتين', 'ليالٍ', 'ليلة'),
     lambda s: s['late_nights'], (1, 10, 30, 100)),
    ('genres', 'mask', 'ذوق متنوّع', lambda t: 'شاهد أعمالاً من ' + count(t, 'تصنيف', 'تصنيفين', 'تصنيفات', 'تصنيفاً'),
     lambda s: len(s['genres']), (5, 10, 15, 20)),
    ('classic', 'reel', 'كلاسيكي', lambda t: 'شاهد ' + count(t, 'فيلم', 'فيلمين', 'أفلام', 'فيلماً') + ' من قبل 1980',
     lambda s: s['old_movies'], (1, 5, 20, 50)),
    ('rewatch', 'repeat', 'لا يُملّ', lambda t: 'أعد مشاهدة فيلم واحد ' + count(t, 'مرة', 'مرتين', 'مرات', 'مرة'),
     lambda s: int((s['rewatched'] or {}).get('playcount') or 0), (2, 3, 5, 10)),
    ('fan', 'star', 'معجب وفيّ', lambda t: 'شاهد ' + count(t, 'عمل', 'عملين', 'أعمال', 'عملاً') + ' لممثل واحد',
     lambda s: (s['actors'][0]['movies'] + s['actors'][0]['shows']) if s['actors'] else 0, (5, 10, 20, 40)),
]


ONE = {'movies': 'شاهد أول فيلم', 'completed': 'أكمل أول مسلسل حتى آخر حلقة',
       'night': 'ابدأ المشاهدة بعد منتصف الليل', 'classic': 'شاهد فيلماً من قبل 1980'}


def _tier(i, n):
    # spread the rungs of a ladder over the four tiers, the last rung always diamond
    if n <= 1:
        return 'gold'
    return TIERS[min(3, int(round(i * 3.0 / (n - 1))))]


def build(summary):
    """List of badges; unlocked first (highest tier first), then the next locked rung of
    each ladder by how close it is. Further locked rungs come last."""
    unlocked, nxt, later = [], [], []
    for key, icon, title, desc, get, targets in LADDERS:
        try:
            value = int(get(summary))
        except Exception:
            value = 0
        shown_next = False
        for i, t in enumerate(targets):
            b = {'key': '%s_%d' % (key, t), 'ladder': key, 'icon': icon, 'title': title,
                 'level': i + 1, 'levels': len(targets),
                 'desc': ONE[key] if (t == 1 and key in ONE) else desc(t), 'value': value, 'target': t,
                 'tier': _tier(i, len(targets)), 'done': value >= t,
                 'pct': min(100, int(100.0 * value / t)) if t else 100}
            if b['done']:
                unlocked.append(b)
            elif not shown_next:
                nxt.append(b)
                shown_next = True
            else:
                later.append(b)
    unlocked.sort(key=lambda b: (-TIERS.index(b['tier']), -b['target']))
    nxt.sort(key=lambda b: -b['pct'])
    later.sort(key=lambda b: -b['pct'])
    return unlocked, nxt, later


def tracks(summary):
    """One row per ladder: the highest tier reached and the progress to the next rung."""
    rows = []
    for key, icon, title, desc, get, targets in LADDERS:
        try:
            value = int(get(summary))
        except Exception:
            value = 0
        reached = [i for i, t in enumerate(targets) if value >= t]
        top = reached[-1] if reached else -1
        nxt = top + 1 if top + 1 < len(targets) else None
        if nxt is None:
            target, text, pct = targets[-1], desc(targets[-1]) if not (targets[-1] == 1 and key in ONE) else ONE[key], 100
        else:
            target = targets[nxt]
            text = ONE[key] if (target == 1 and key in ONE) else desc(target)
            pct = min(100, int(100.0 * value / target)) if target else 100
        rows.append({'ladder': key, 'icon': icon, 'title': title, 'desc': text, 'value': value,
                     'target': target, 'level': top + 1, 'levels': len(targets),
                     'tier': _tier(top, len(targets)) if top >= 0 else 'locked',
                     'complete': nxt is None, 'pct': pct})
    order = {t: i for i, t in enumerate(('diamond', 'gold', 'silver', 'bronze', 'locked'))}
    rows.sort(key=lambda r: (order[r['tier']], -r['pct']))
    return rows
