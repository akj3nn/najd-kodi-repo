# -*- coding: utf-8 -*-
"""Ready-made home sections (Korean, Anime, Arabic, Turkish, British…) and full home themes.

Content comes from TMDb Helper (a dependency of every Arctic Fuse): its `discover` list passes TMDb's
own filters through (`with_original_language`, `with_origin_country`, `with_genres` with `with_id=True`,
`with_separator=OR` for several genres) — checked against TMDb Helper's source. Library sections use
Kodi's own database and the skin's smart playlists, and need no internet.

Nothing here writes files: builders return MenuEditors so the UI can preview, confirm, back up and save."""
import os

from resources.lib.menus.model import MenuEditor, is_disabled

TMDB = 'plugin.video.themoviedb.helper'
RELOAD = '&widget=true&reload=$INFO[Window(Home).Property(TMDbHelper.Widgets.Reload)]'
SORTS = {
    'popular': ('الأكثر شهرة', 'sort_by=popularity.desc'),
    'top': ('الأعلى تقييماً', 'sort_by=vote_average.desc&vote_count.gte=150'),
    'new_movie': ('الأحدث', 'sort_by=primary_release_date.desc&primary_release_date.lte=t-0&vote_count.gte=5'),
    'new_tv': ('الأحدث', 'sort_by=first_air_date.desc&first_air_date.lte=t-0&vote_count.gte=5'),
}
KIND = {'movie': 'أفلام', 'tv': 'مسلسلات'}


def tmdb_list(info, tmdb_type, label, style='Poster'):
    return {'label': label, 'path': 'plugin://%s/?info=%s&tmdb_type=%s%s' % (TMDB, info, tmdb_type, RELOAD),
            'target': 'videos', 'widget_style': style}


def discover(tmdb_type, filters, sort, prefix, style='Poster'):
    s = SORTS['new_%s' % tmdb_type] if sort == 'new' else SORTS[sort]
    params = '%s&%s&with_id=True' % (filters, s[1])
    if '|' in filters and 'with_genres' in filters:
        params += '&with_separator=OR'
    return {'label': '%s: %s %s' % (prefix, KIND[tmdb_type], s[0]),
            'path': 'plugin://%s/?info=discover&tmdb_type=%s&%s%s' % (TMDB, tmdb_type, params, RELOAD),
            'target': 'videos', 'widget_style': style}


def lang(code, name, tv_first=True, extra=''):
    f = 'with_original_language=%s%s' % (code, extra)
    order = (('tv', 'popular'), ('movie', 'popular'), ('tv', 'new'), ('movie', 'new'), ('tv', 'top'), ('movie', 'top'))
    if not tv_first:
        order = tuple(sorted(order, key=lambda o: o[0] != 'movie'))
    return [discover(t, f, s, name) for t, s in order]


def country(codes, name):
    f = 'with_origin_country=%s' % codes
    return [discover(t, f, s, name) for t, s in
            (('tv', 'popular'), ('movie', 'popular'), ('tv', 'new'), ('movie', 'new'), ('tv', 'top'))]


def genre(name, movie_ids=None, tv_ids=None):
    out = []
    for t, ids in (('movie', movie_ids), ('tv', tv_ids)):
        if ids:
            out += [discover(t, 'with_genres=%s' % ids, s, name) for s in ('popular', 'new', 'top')]
    return out


def library(paths):
    return [{'label': label, 'path': path, 'target': 'videos', 'widget_style': 'Poster'} for label, path in paths]


# id: (title, [icon candidates], widgets, needs_tmdb)
SECTIONS = {
    'movies': ('أفلام', ('film', 'clapperboard'), [
        tmdb_list('trending_week', 'movie', 'أفلام رائجة هذا الأسبوع', 'Landscape'),
        tmdb_list('now_playing', 'movie', 'في السينما الآن'),
        tmdb_list('popular', 'movie', 'أفلام مشهورة'),
        tmdb_list('top_rated', 'movie', 'أفلام الأعلى تقييماً'),
        tmdb_list('upcoming', 'movie', 'أفلام قادمة')], True),
    'tv': ('مسلسلات', ('tv',), [
        tmdb_list('trending_week', 'tv', 'مسلسلات رائجة هذا الأسبوع', 'Landscape'),
        tmdb_list('airing_today', 'tv', 'تُعرض اليوم'),
        tmdb_list('popular', 'tv', 'مسلسلات مشهورة'),
        tmdb_list('top_rated', 'tv', 'مسلسلات الأعلى تقييماً'),
        tmdb_list('on_the_air', 'tv', 'مستمرة هذا الأسبوع')], True),
    'korean': ('كوري', ('earth-asia', 'globe'), lang('ko', 'كوري'), True),
    'anime': ('أنمي', ('torii-gate', 'user-ninja', 'dragon'),
              [discover(t, 'with_genres=16&with_original_language=ja', s, 'أنمي') for t, s in
               (('tv', 'popular'), ('movie', 'popular'), ('tv', 'new'), ('tv', 'top'), ('movie', 'top'))], True),
    'arabic': ('عربي', ('mosque', 'landmark-dome', 'star-and-crescent'), lang('ar', 'عربي'), True),
    'gulf': ('خليجي', ('landmark-dome', 'mosque'), country('SA|AE|KW|QA|BH|OM', 'خليجي'), True),
    'egyptian': ('مصري', ('landmark', 'sun'), country('EG', 'مصري'), True),
    'turkish': ('تركي', ('star-and-crescent', 'moon'), lang('tr', 'تركي'), True),
    'british': ('بريطاني', ('crown', 'castle'), country('GB', 'بريطاني'), True),
    'spanish': ('إسباني', ('sun', 'guitar'), lang('es', 'إسباني'), True),
    'indian': ('هندي', ('masks-theater', 'star'), lang('hi', 'هندي', tv_first=False), True),
    'japanese': ('ياباني', ('torii-gate', 'earth-asia'), lang('ja', 'ياباني', extra='&without_genres=16'), True),
    'chinese': ('صيني', ('dragon', 'earth-asia'), lang('zh', 'صيني'), True),
    'french': ('فرنسي', ('landmark', 'earth-europe'), lang('fr', 'فرنسي', tv_first=False), True),
    'kids': ('أطفال', ('children', 'child', 'baby'),
             [discover('tv', 'with_genres=10762', 'popular', 'أطفال'),
              discover('movie', 'with_genres=10751|16', 'popular', 'أطفال'),
              discover('movie', 'with_genres=10751|16', 'new', 'أطفال'),
              discover('movie', 'with_genres=16', 'top', 'كرتون')], True),
    'documentary': ('وثائقي', ('book-open', 'earth-africa'), genre('وثائقي', '99', '99'), True),
    'action': ('أكشن', ('fire', 'fire2'), genre('أكشن', '28', '10759'), True),
    'comedy': ('كوميدي', ('smiley',), genre('كوميدي', '35', '35'), True),
    'horror': ('رعب', ('ghost',), genre('رعب', '27'), True),
    'scifi': ('خيال علمي', ('rocket', 'user-astronaut'), genre('خيال علمي', '878', '10765'), True),
    'romance': ('رومانسي', ('heart',), genre('رومانسي', '10749'), True),
    'my_movies': ('أفلامي', ('film', 'video'), library([
        ('أكمل المشاهدة', 'special://skin/extras/playlists/InProgressMovies.xsp'),
        ('أحدث أفلامي', 'videodb://recentlyaddedmovies/'),
        ('لم أشاهدها', 'special://skin/extras/playlists/UnwatchedMovies.xsp'),
        ('الأعلى تقييماً في مكتبتي', 'special://skin/extras/playlists/TopRatedMovies.xsp'),
        ('أفلام عشوائية', 'special://skin/extras/playlists/RandomMovies.xsp')]), False),
    'apps': ('تطبيقاتي', ('video-addons', 'addons', 'addon'), [
        {'label': 'تطبيقاتي', 'path': 'addons://sources/video/', 'target': 'videos', 'widget_style': 'Square'},
        {'label': 'المفضلة', 'path': 'favourites://', 'target': 'videos', 'widget_style': 'Square'}], False),
    # «تلفزيون» pages: history first, then this week, then this month
    'series_page': ('مسلسلات', ('tv',), [
        {'label': 'سجل المسلسلات', 'path': 'special://skin/extras/playlists/RecentEpisodes.xsp', 'target': 'videos',
         'widget_style': 'Landscape'},
        tmdb_list('trending_week', 'tv', 'الأشهر هذا الأسبوع', 'Landscape'),
        {'label': 'الأشهر هذا الشهر', 'target': 'videos', 'widget_style': 'Landscape',
         'path': 'plugin://%s/?info=discover&tmdb_type=tv&sort_by=popularity.desc&air_date.gte=t-30&air_date.lte=t-0'
                 '&vote_count.gte=20&with_id=True%s' % (TMDB, RELOAD)}], False),
    'movies_page': ('أفلام', ('film', 'clapperboard'), [
        {'label': 'سجل الأفلام', 'path': 'special://skin/extras/playlists/RecentMovies.xsp', 'target': 'videos',
         'widget_style': 'Landscape'},
        tmdb_list('trending_week', 'movie', 'الأفضل هذا الأسبوع', 'Landscape'),
        {'label': 'الأفضل هذا الشهر', 'target': 'videos', 'widget_style': 'Landscape',
         'path': 'plugin://%s/?info=discover&tmdb_type=movie&sort_by=vote_average.desc&primary_release_date.gte=t-45'
                 '&primary_release_date.lte=t-0&vote_count.gte=30&with_id=True%s' % (TMDB, RELOAD)}], False),
    'my_tv': ('مسلسلاتي', ('tv', 'video'), library([
        ('أكمل المشاهدة', 'special://skin/extras/playlists/InProgressEpisodes.xsp'),
        ('أحدث الحلقات', 'videodb://recentlyaddedepisodes/'),
        ('مسلسلات قيد المشاهدة', 'videodb://inprogresstvshows/'),
        ('لم أشاهدها', 'special://skin/extras/playlists/UnwatchedTVShows.xsp')]), False),
}

# AF1/AF2 tabs under a section (browse the library). Online sections need none: their rows are the content.
LIBRARY_TABS = {
    'movies': (('مكتبة الأفلام', 'library://video/movies/titles.xml/'), ('حسب النوع', 'library://video/movies/genres.xml/')),
    'tv': (('مكتبة المسلسلات', 'library://video/tvshows/titles.xml/'), ('حسب النوع', 'library://video/tvshows/genres.xml/')),
    'my_movies': (('كل أفلامي', 'library://video/movies/titles.xml/'), ('حسب النوع', 'library://video/movies/genres.xml/'),
                  ('حسب السنة', 'library://video/movies/years.xml/')),
    'my_tv': (('كل مسلسلاتي', 'library://video/tvshows/titles.xml/'), ('حسب النوع', 'library://video/tvshows/genres.xml/')),
}

# id: (title, description, [section ids], accent ARGB, widget style)
THEMES = (
    ('najd', 'نجد الكلاسيكي', 'متوازن للعائلة العربية', ('movies', 'tv', 'arabic', 'korean', 'anime', 'kids'),
     'ffe9b949', 'Poster'),
    ('arab', 'عربي وخليجي', 'المحتوى العربي أولاً', ('arabic', 'gulf', 'egyptian', 'turkish', 'movies', 'kids'),
     'ff5ccb8a', 'Poster'),
    ('asia', 'آسيا', 'كوري، أنمي، ياباني، صيني، هندي', ('korean', 'anime', 'japanese', 'chinese', 'indian', 'movies'),
     'ffe91e63', 'Poster'),
    ('world', 'سينما عالمية', 'بريطاني، إسباني، فرنسي ووثائقي', ('movies', 'tv', 'british', 'spanish', 'french',
                                                              'documentary'), 'ff0091ea', 'Landscape'),
    ('series', 'عشّاق المسلسلات', 'مسلسلات من كل مكان', ('tv', 'korean', 'turkish', 'british', 'spanish', 'anime'),
     'ff8e6cef', 'Poster'),
    ('cinema', 'عشّاق الأفلام', 'حسب النوع: أكشن، كوميدي، رعب، خيال علمي', ('movies', 'action', 'comedy', 'horror',
                                                                       'scifi', 'romance'), 'fff4511e', 'Landscape'),
    ('family', 'عائلي', 'آمن للصغار مع الكرتون والوثائقي', ('kids', 'anime', 'movies', 'documentary', 'comedy'),
     'fff08a3c', 'Poster'),
    ('otaku', 'عالم الأنمي', 'أنمي أولاً مع الياباني والخيال', ('anime', 'japanese', 'kids', 'scifi', 'action'),
     'ff00b8d4', 'Poster'),
    ('offline', 'مكتبتي فقط', 'من ملفاتك فقط — بدون إنترنت', ('my_movies', 'my_tv'), 'ffffffff', 'Poster'),
    ('simple', 'بسيط', 'ثلاثة أقسام فقط وواجهة هادئة', ('movies', 'tv', 'arabic'), 'ffb0bec5', 'Landscape'),
    ('glass', 'زجاجي هادئ', 'إحساس تطبيقات البث الأنيقة: قائمة علوية نصية، صورة كبيرة، بطاقات عريضة، زجاج داكن',
     ('movies', 'tv', 'kids', 'my_movies', 'my_tv'), 'ffffffff', ''),
    ('tv_home', 'تلفزيون', 'الرئيسية صف تطبيقاتك الكبير فقط؛ يمين: مسلسلات (السجل، الأشهر هذا الأسبوع ثم الشهر)، '
     'ويمين مرة ثانية: أفلام (السجل، الأفضل هذا الأسبوع ثم الشهر)',
     ('series_page', 'movies_page'), 'ffffffff', ''),
    ('glass_side', 'زجاجي جانبي', 'صورة بعرض الشاشة وقائمة جانبية للأقسام والتطبيقات، وتحتها «أكمل المشاهدة» ببطاقات عريضة',
     ('movies', 'tv', 'kids', 'apps', 'my_movies', 'my_tv'), 'ffffffff', ''),
    ('glass_dock', 'زجاجي بشريط تطبيقات', 'صورة كبيرة وتحتها صف أيقونات تطبيقاتك مستديرة، ثم «أكمل المشاهدة» والرائج',
     ('movies', 'tv', 'apps', 'kids'), 'ffffffff', ''),
)

# Rows of the start page (AF3 homewidgets) for themes that design it too. '' style = keep each row's own style.
THEME_HOME = {
    'glass': (
        ('أكمل المشاهدة', 'special://skin/extras/playlists/InProgressEpisodes.xsp', 'Landscape', False),
        ('أفلام لم تكملها', 'special://skin/extras/playlists/InProgressMovies.xsp', 'Landscape', False),
        ('الرائج هذا الأسبوع', 'trending_week:movie', 'Landscape', True),
        ('أفضل 10 مسلسلات', 'top_rated:tv', 'Ranked', True),
        ('جديد في السينما', 'now_playing:movie', 'Poster', True),
        ('مسلسلات رائجة', 'trending_week:tv', 'Poster', True),
        ('أحدث ما أُضيف لمكتبتي', 'videodb://recentlyaddedmovies/', 'Poster', False),
    ),
}
# the two variants share the calm-glass start page; the dock puts the apps row first
THEME_HOME['glass_side'] = THEME_HOME['glass']
THEME_HOME['tv_home'] = (('تطبيقاتي', 'plugin://script.najd.skinassistant/?action=apps&reload='
                                       '$INFO[Window(Home).Property(NajdApps.Reload)]', 'Landscape', False),)
THEME_HOME['glass_dock'] = (('تطبيقاتي', 'addons://sources/video/', 'Square', False),) + THEME_HOME['glass']


# The rest of each theme's look. bg: Home background colour keyword (the skin's blur set); dialog: window
# background; zoom: interface size (percent); bools: skin options (only applied when the skin has them).
THEME_LOOK = {
    'najd': {'bg': 'coal', 'dialog': 'Coal', 'zoom': 0, 'bools': {'TMDbHelper.EnableBlur': False}},
    'arab': {'bg': 'green', 'dialog': 'Green', 'zoom': 0, 'bools': {}},
    'asia': {'bg': 'purple', 'dialog': 'Purple', 'zoom': 0, 'bools': {}},
    'world': {'bg': 'slate', 'dialog': 'Slate', 'zoom': 0, 'bools': {'TMDbHelper.EnableBlur': True}},
    'series': {'bg': 'purple', 'dialog': 'Purple', 'zoom': 0, 'bools': {}},
    'cinema': {'bg': ('onyx', 'coal'), 'dialog': ('Onyx', 'Coal'), 'zoom': 0, 'bools': {'TMDbHelper.EnableBlur': True}},
    'family': {'bg': 'orange', 'dialog': 'Blush', 'zoom': 6,
               'bools': {'Textboxes.DisableAutoscroll': True, 'TMDbHelper.EnableBlur': False}},
    'otaku': {'bg': 'blue', 'dialog': 'Blue', 'zoom': 0, 'bools': {}},
    'offline': {'bg': 'classic', 'dialog': '', 'zoom': 0, 'bools': {'TMDbHelper.EnableBlur': False}},
    'glass': {'bg': ('onyx', 'coal'), 'dialog': ('Onyx', 'Coal'), 'zoom': 0,
              'bools': {'TMDbHelper.EnableBlur': True, 'HomeSwitcher.Vertical': False, 'HomeSwitcher.EnableIcons': False,
                        'HomeSwitcher.DisableDate': True, 'Widgets.DisableNoResultsItem': True,
                        'Widgets.EnableShowMore': False, 'Spotlight.EnableSlide': True, 'Labels.Autoscroll': False,
                        'Background.DisableVideo': True},
              'strings': {'InfoTags.Style': 'Pill', 'HomeSwitcher.Home.Mode': 'Standard'}},
    'simple': {'bg': 'slate', 'dialog': 'Slate', 'zoom': 4,
               'bools': {'TMDbHelper.EnableBlur': False, 'Background.DisableVideo': True,
                         'Spotlight.EnableSlide': False, 'Labels.Autoscroll': False}},
}


THEME_LOOK['glass_side'] = dict(THEME_LOOK['glass'], bools=dict(THEME_LOOK['glass']['bools'],
                                                                **{'HomeSwitcher.Vertical': True}))
THEME_LOOK['glass_dock'] = dict(THEME_LOOK['glass'])
THEME_LOOK['tv_home'] = dict(THEME_LOOK['glass'])


class SectionBuilder(object):
    def __init__(self, ctx):
        self.ctx = ctx
        self.skin = ctx.skin
        self.styles = set(self.skin.widget_styles())
        self.tmdb_ok = bool((ctx.kodi.addon(TMDB) or {}).get('enabled'))

    # ---------- one section ----------
    def available(self, sid):
        return self.tmdb_ok or not SECTIONS[sid][3]

    def icon(self, sid):
        return self.icon_named(SECTIONS[sid][1])

    def icon_named(self, names):
        folder = os.path.join(self.skin.path, 'extras', 'icons')
        for name in names:
            if os.path.isfile(os.path.join(folder, name + '.png')):
                return 'special://skin/extras/icons/%s.png' % name
        return ''

    def widgets(self, sid, style=None):
        out = []
        for w in SECTIONS[sid][2]:
            w = dict(w)
            p = w['path']
            if p.startswith('special://skin/') and not os.path.exists(self.ctx.kodi.translate(p)):
                continue                           # this skin has no such playlist
            if not self.tmdb_ok and p.startswith('plugin://%s/' % TMDB):
                continue
            st = style or w.get('widget_style')
            if st and st in self.styles:
                w['widget_style'] = st
            else:
                w.pop('widget_style', None)
            out.append(w)
        return out

    def main_path(self, sid):
        first = SECTIONS[sid][2][0]['path'].split('&widget=true')[0]
        return 'ActivateWindow(Videos,"%s",return)' % first

    # ---------- where sections go ----------
    def ref(self, name):
        for r in self.skin.menus():
            if r.name == name:
                return r
        return None

    @property
    def af3(self):
        return self.skin.family == 'arctic_fuse_3'

    def free_slots(self):
        if not self.af3:
            return None                            # unlimited main menu items
        ed = MenuEditor(self.ctx, self.ref('hubs'))
        return len([h for h in ed.items if isinstance(h, dict) and is_disabled(h) and h.get('window')])

    def add_sections(self, ids, placement='sections', style=None):
        """Editors that add the sections. placement: 'sections' (new home sections) or 'rows' (AF3: rows on
        the home page). Raises ValueError with an Arabic message when it cannot be done."""
        ids = [i for i in ids if self.available(i)]
        if not ids:
            raise ValueError('هذه الأقسام تحتاج إضافة TMDb Helper مفعّلة.')
        if placement == 'rows':
            ed = MenuEditor(self.ctx, self.ref('homewidgets'))
            for sid in ids:
                for w in self.widgets(sid, style)[:3]:
                    ed.add(None, None, w)
            return [ed]
        if self.af3:
            return self._af3_hubs(ids, style, replace=False)
        main = next((r for r in self.skin.menus() if r.main), None)
        if not main:
            raise ValueError('لم أجد القائمة الرئيسية في هذا السكن.')
        ed = MenuEditor(self.ctx, main)
        for sid in ids:
            ed.add(None, None, self._item(sid, style))
        return [ed]

    def _item(self, sid, style):
        return {'label': SECTIONS[sid][0], 'icon': self.icon(sid), 'path': self.main_path(sid), 'target': '',
                'widgets': self.widgets(sid, style)}

    def _af3_hubs(self, ids, style, replace):
        hubs = MenuEditor(self.ctx, self.ref('hubs'))
        slots = [h for h in hubs.items if isinstance(h, dict) and h.get('window')]
        targets = slots if replace else [h for h in slots if is_disabled(h)]
        if len(ids) > len(targets):
            raise ValueError('Arctic Fuse 3 فيه %d خانات أقسام %s، وطلبت %d. اختر أقل، أو أضفها كصفوف في الرئيسية، '
                             'أو استخدم ثيماً جاهزاً.' % (len(targets), 'فارغة فقط' if not replace else '', len(ids)))
        eds = [hubs]
        order = []
        for sid, hub in zip(ids, targets):
            hub['label'] = SECTIONS[sid][0]
            hub['icon'] = self.icon(sid) or hub.get('icon', '')
            hub['disabled'] = ''
            order.append(hub)
            w = str(hub['window'])
            for suffix, items in (('widgets', self.widgets(sid, style)), ('submenu', [])):
                r = self.ref(w + suffix)
                if r:
                    e = MenuEditor(self.ctx, r)
                    e.replace_all(items, '%s ← %s' % (r.title, SECTIONS[sid][0]))
                    eds.append(e)
        if replace:
            for hub in slots:
                if hub not in order:
                    hub['disabled'] = 'True'
            rest = [h for h in hubs.items if h not in order]
            hubs.items[:] = order + rest
        hubs.ops.append('أقسام: %s' % '، '.join(SECTIONS[s][0] for s in ids))
        return eds

    # ---------- whole themes ----------
    def theme(self, tid):
        return next(t for t in THEMES if t[0] == tid)

    def theme_editors(self, tid):
        _id, title, _desc, ids, _accent, style = self.theme(tid)
        ids = [i for i in ids if self.available(i)]
        if not ids:
            raise ValueError('هذا الثيم يحتاج إضافة TMDb Helper مفعّلة.')
        if self.af3:
            eds = self._af3_hubs(ids, style, replace=True)
            home = self.home_rows(tid)
            ref = self.ref('homewidgets')
            if home and ref:
                he = MenuEditor(self.ctx, ref)
                he.replace_all(home, 'الصفحة الرئيسية للثيم «%s»' % title)
                eds.append(he)
            return eds
        main = next((r for r in self.skin.menus() if r.main), None)
        ed = MenuEditor(self.ctx, main)
        items = [self._item(sid, style) for sid in ids]
        home = self.home_rows(tid)
        if home:                                   # AF1/AF2: the start page becomes the first section
            first = home[0]['path']
            items.insert(0, {'label': 'الآن', 'icon': self.icon_named(('home', 'videoplay', 'video')), 'target': '',
                             'path': 'ActivateWindow(Videos,"%s",return)' % first, 'widgets': home})
        ed.replace_all(items, 'الثيم «%s»' % title)
        eds = [ed]
        tabs = self.ref(getattr(self.skin, 'TABS_MENU', '') or '')
        if tabs:
            # AF1/AF2: the old tabs belong to sections that no longer exist; give library sections browse tabs
            from resources.lib.menus.model import new_guid, all_guids
            for item in ed.items:
                item['guid'] = new_guid(all_guids(ed.items))
            te = MenuEditor(self.ctx, tabs)
            items = []
            for sid, item in zip(ids, ed.items[1:] if home else ed.items):
                for label, path in LIBRARY_TABS.get(sid, ()):
                    items.append({'label': label, 'path': path, 'target': 'videos', 'icon': '',
                                  'sidemenu_guid': item['guid']})
            te.replace_all(items, 'تبويبات الثيم «%s»' % title)
            eds.append(te)
        return eds

    def home_rows(self, tid):
        """The theme's start-page rows that this box can show (installed playlists, TMDb Helper enabled)."""
        out = []
        for label, src, style, online in THEME_HOME.get(tid, ()):
            if online and not self.tmdb_ok:
                continue
            if ':' in src and '://' not in src:
                info, kind = src.split(':')
                w = tmdb_list(info, kind, label, style)
            else:
                if src.startswith('special://skin/') and not os.path.exists(self.ctx.kodi.translate(src)):
                    continue
                w = {'label': label, 'path': src, 'target': 'videos', 'widget_style': style}
            if w.get('widget_style') not in self.styles:
                w.pop('widget_style', None)
            out.append(w)
        return out

    def theme_look(self, tid):
        """(skin_commands, kodi_settings, summary_lines) that give the theme its whole look, using only what the
        installed skin really offers: its own colour scheme for the accent when one matches, else the accent
        colour; the matching Home background and window background; skin options; interface size."""
        from resources.lib.ux.skinoptions import SkinOptions
        o = SkinOptions(self.ctx)
        accent = self.theme(tid)[4]
        look = THEME_LOOK.get(tid, {})
        cmds, summary = [], []
        scheme = o.scheme_for_accent(accent)
        if scheme:
            cmds += scheme[1]
            summary.append('ثيم ألوان السكن: %s' % scheme[0])
        elif any(n == 'focuscolor.name' for n, _t, _p in o.colour_settings()):
            cmds += o.accent_commands(accent)
            if any(n == 'gradientcolor.name' for n, _t, _p in o.colour_settings()):
                cmds.append('Skin.SetString(gradientcolor.name,%s)' % accent)     # AF1/AF2 focus bubble
            summary.append('لون التمييز: #%s' % accent[2:].upper())
        bgs = look.get('bg')
        bg = next((p for p in (o.background_for(k) for k in (bgs if isinstance(bgs, tuple) else (bgs,))) if p), None)
        if bg:
            cmds += o.background_commands(bg)
            summary.append('خلفية السكن: %s' % next((l for l, p in o.backgrounds() if p == bg), bg))
        dialogs = dict((v, l) for l, v in o.dialog_backgrounds())
        wanted = look.get('dialog')
        wanted = wanted if isinstance(wanted, tuple) else (wanted,) if wanted is not None else ()
        v = next((w for w in wanted if w in dialogs), None)
        if v is not None:
            cmds.append('Skin.SetString(%s,%s)' % (o.DIALOG_IMAGE, v) if v else 'Skin.Reset(%s)' % o.DIALOG_IMAGE)
            summary.append('خلفية النوافذ: %s' % dialogs[v])
        for name, want in look.get('bools', {}).items():
            if o.has_bool(name):
                cmds.append('Skin.SetBool(%s)' % name if want else 'Skin.Reset(%s)' % name)
        strings = [(n, v) for n, v in look.get('strings', {}).items()
                   if ('skin.string(%s' % n).lower() in o.index.lower()]
        cmds += ['Skin.SetString(%s,%s)' % (n, v) for n, v in strings]
        n_opts = len([n for n in look.get('bools', {}) if o.has_bool(n)]) + len(strings)
        if n_opts:
            summary.append('خيارات السكن: %d' % n_opts)
        cmds += o.texture_commands()          # AF1/AF2: the focus highlight textures follow the new colours
        kodi = {}
        if look.get('zoom') is not None:
            kodi['lookandfeel.skinzoom'] = look['zoom']
            summary.append('حجم الواجهة: %+d%%' % look['zoom'] if look['zoom'] else 'حجم الواجهة: الأصلي')
        return cmds, kodi, summary


def apply_theme(ctx, tid, rebuild=True):
    """Apply a whole theme without any dialog (RunScript(script.najd.skinassistant,theme=<id>)).
    Saves the current layout and look first, exactly like the window does. Returns the summary lines."""
    import time
    from resources.lib.ux.layouts import Layouts
    from resources.lib.ux.skinoptions import LookChanger, Looks
    b = SectionBuilder(ctx)
    title = b.theme(tid)[1]
    eds = b.theme_editors(tid)
    cmds, kodi_vals, summary = b.theme_look(tid)
    stamp = time.strftime('%H:%M')
    Layouts(ctx).save('قبل الثيم «%s» %s' % (title, stamp))
    Looks(ctx).save('قبل الثيم «%s» %s' % (title, stamp))
    for e in eds:
        e.save('الثيم «%s»' % title)
    LookChanger(ctx).run(cmds, 'مظهر الثيم «%s»' % title)
    LookChanger(ctx).set_kodi(kodi_vals, 'مظهر الثيم «%s»' % title)
    if rebuild:
        ctx.skin.rebuild_home()
    return summary
