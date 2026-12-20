# -*- coding: utf-8 -*-
"""حذف الإعلانات وأسطر المترجمين من الترجمة.

نوعان من الأسطر:
- «قوي»: لا يأتي أبداً في كلام الشخصيات (روابط، بريد، أسماء مواقع الترجمة والأفلام،
  «ترجمة وتعديل»، «ضبط التوقيت: فلان»، «لا تنسونا من صالح دعائكم»...).
  يُحذف من أي مكان في الترجمة.
- «طرفي»: محتمل في الكلام لكنه في البداية والنهاية غالباً إعلان («ترجمة أحمد»، اسم لاتيني
  قصير مثل M-EnC، «تابعونا»، «أتمنى أن تنال إعجابكم»، «مشاهدة ممتعة»...). يُحذف في أول 10 دقائق
  وآخر 10 دقائق، أو إذا جاء في لقطة إعلان مؤكد أو ملاصقاً لها.

جُرّب على 95 سطراً إعلانياً حقيقياً وعلى 4500 سطر من حوار أفلام مترجمة (بلا حذف خاطئ)."""
import re

_TAGS = re.compile(r'<[^>]+>|\{[^}]*\}')

# مواقع الترجمة والأفلام والمترجمين المعروفين
_SITES = (r'opensubtitles|subscene|subdl|subsource|osdb\.link|addic7ed|podnapisi|yts(?:\.\w+)?\b|yify|'
          r'explosiveskull|egy\s*best|arab\s*seed|shahid\s*4\s*u|fasel\s*hd|cima\s*4\s*u|my\s*cima|we\s*cima|'
          r'akwam|movizland|egy\s*dead|arabic-?toons|aflam\s*hq|cimaclub|tuktuk\s*cinema|'
          r'ايجي ?بست|إيجي ?بست|عرب ?سيد|ماي ?سيما|وي ?سيما|اكوام|أكوام|فاصل ?اعلاني|سيما ?فور ?يو|'
          r'شاهد ?فور ?يو|موفيز ?لاند|ستار ?تايمز')

STRONG = [
    r'https?://', r'\bwww\.', r'[\w.+-]+@[\w-]+\.\w{2,}',                      # روابط وبريد
    r'\b[\w-]{2,}\.(?:com|net|org|co|tv|me|io|ws|xyz|cc|info|cam|online|site|top|live|link|mx|am|lt|to|sx)\b',
    r'(?:facebook|fb|instagram|twitter|t|youtube)\.(?:com|me)/',
    _SITES,
    r'advertise your product|become vip|support us and',
    r'^\s*(?:subtitles?|subbed|translat(?:ed|ion)|synced?|resync(?:ed)?|corrected|ripped|encoded|'
    r'downloaded|transcript)\b.{0,25}\b(?:by|from)\b',
    r'\bsync\s*(?:&|and)\s*correct',
    # المترجم والمزامنة: «ترجمة وتعديل»، «تمت الترجمة»، «ضبط التوقيت: فلان»
    r'(?:ترجمة|ترجمه|الترجمة)\s*(?:و|\+|&)\s*(?:تعديل|إعداد|اعداد|تدقيق|ضبط|مراجعة|تنسيق|توقيت)',
    r'(?:إعداد|اعداد|تعديل|تدقيق)\s*(?:و|\+|&)\s*(?:ترجمة|ترجمه)',
    r'(?:مراجعة|تدقيق)\s*(?:و|\+|&)\s*(?:تدقيق|مراجعة)',
    r'^[\s\-–ـ(|]*(?:الترجمة|ترجمة|ترجمه|تعريب|مراجعة|تدقيق)\s+[^\s:：]+\s*[:：]',
    r'(?:على|في|زوروا|زيارة)\s+موقعنا',
    r'تمت?\s+(?:الترجمة|الترجمه|المزامنة|المزامنه|المراجعة|ترجمة|مزامنة)',
    r'(?:الترجمة|الترجمه|ترجمة|ترجمه|تعريب|مزامنة|المزامنة|سينك|تدقيق|مراجعة)\s*(?:بواسطة|بواسطه|من قبل)',
    r'^[\s\-–ـ(|]*(?:تمت?\s+)?(?:الترجمة|الترجمه|ترجمة|ترجمه|تعريب|تدقيق(?:\s+لغوي)?|مراجعة|المراجعة|'
    r'إعداد|اعداد|تعديل\s+(?:ال)?توقيت|ضبط\s+(?:ال)?توقيت|المزامنة|مزامنة|سينك|تنسيق)\s*[:：|\-–ـ]',
    r'[:：]\s*(?:ضبط|تعديل)\s+(?:ال)?توقيت|(?:ضبط|تعديل)\s+(?:ال)?توقيت\s*[:：)]|\(\s*(?:ضبط|تعديل)\s+(?:ال)?توقيت',
    r'[A-Za-z][\w.\-]*\s*[:：]?\s*(?:ضبط|تعديل)\s+(?:ال)?توقيت|(?:ضبط|تعديل)\s+(?:ال)?توقيت\s+[A-Za-z]',
    r'توقيت\s+(?:هذه|لهذه)\s+النسخة|ليتوافق مع نسخة',
    # الأمنيات والدعاء والحقوق
    # أمنية تذكر الترجمة نفسها («أتمنى أن تنال الترجمة إعجابكم»)
    r'(?:أتمنى|اتمنى|نتمنى|أرجو|ارجو|نرجو)\s+(?:أن|ان)\s+(?:تنال|ينال|تكون)\s+(?:هذه\s+)?(?:الترجمة|الترجمه)',
    r'(?:لا\s+)?(?:تنسونا|تنسوني)\s+(?:من\s+)?(?:صالح\s+)?(?:دعائكم|دعاءكم|الدعاء|دعواتكم)',
    r'صالح\s+(?:دعائكم|دعواتكم)',
    r'(?:جميع\s+)?(?:ال)?حقوق\s+(?:ال)?(?:ترجمة\s+|ترجمه\s+)?(?:محفوظة|محفوظه)',
    r'يمنع\s+(?:نقل|نسخ|حذف)|عدم\s+حذف\s+(?:ال)?حقوق|دون\s+ذكر\s+المصدر',
    r'مع\s+تحيات[يى]?\s*(?:فريق|أخوكم|اخوكم|[:：])',
    r'حصري(?:اً|ا|ًا)?\s+(?:على|لـ|ل\s)',
    r'(?:زوروا|تابعونا|تابعوني|انضموا|اشتركوا)\s+(?:في|على|ل|موقع|قنا|عبر)',
    r'قنا(?:تنا|ة\s+الترجمة)\s+(?:على|في)',
    r'إهداء\s+(?:إلى|الى|لـ)\s+(?:موقع|منتدى|فريق|كل)',
    r'بالتعاون\s+مع\s+(?:موقع|منتدى|فريق)',
    # أذكار تُضاف للترجمة (صيغ طويلة لا تأتي في ترجمة حوار)
    r'سبحان\s+الله\s+وبحمده', r'اللهم\s+صل(?:ِّ)?\s+(?:وسلم\s+)?على', r'صلوا\s+على\s+(?:النبي|الحبيب)',
    r'[أا]ستغفر\s+الله\s+العظيم\s+و[أا]توب', r'لا\s+إله\s+إلا\s+أنت\s+سبحانك',
]

EDGE = [
    r'^[\s\-–ـ(]*(?:ترجمة|ترجمه|تعريب|تدقيق|مراجعة|تعديل|إعداد|اعداد)\s+[^\s.,،؟?!:]+(?:\s+[^\s.,،؟?!:]+){0,3}\s*$',
    r'تابعونا|تابعوني|للاعلان|للإعلان|اشترك\s+في\s+القناة',
    r'تيليجرام|تليجرام|تلغرام|telegram|انستقرام|إنستغرام|انستغرام|instagram|فيس\s*بوك|فيسبوك|facebook|تويتر|twitter|يوتيوب|youtube',
    # قد تقولها شخصية («أتمنى أن تنال إعجابكم» عن طبق أو هدية): إعلان في الأطراف أو بجانب إعلان مؤكد فقط
    r'(?:أتمنى|اتمنى|نتمنى|أرجو|ارجو|نرجو)\s+(?:أن|ان)\s+(?:تنال|ينال|تكون).{0,30}(?:إعجاب|اعجاب|رضا)',
    r'(?:مشاهدة|مشاهده)\s+(?:ممتعة|ممتعه)', r'لا\s+تنسوا\s+الدعاء', r'دعواتكم\s+(?:لي|لنا)',
    r'شكر\s+خاص', r'فريق\s+(?:ال)?ترجمة', r'^[\s\-–ـ]*فريق\s+\S+(?:\s+\S+){0,2}\s*$', r'(?:نتمنى|أتمنى|اتمنى)\s+لكم',
]

_STRONG_RE = re.compile('|'.join('(?:%s)' % p for p in STRONG), re.I)
_EDGE_RE = re.compile('|'.join('(?:%s)' % p for p in EDGE), re.I)
_ARABIC = re.compile(u'[ء-ي]')
_LATIN_TAG = re.compile(r'^[\s|\-=~*_.]*[A-Za-z][A-Za-z0-9.\-_ ]{1,24}[\s|\-=~*_.]*$')  # «| ahmtie |» أو «M-EnC»


def plain(text):
    return _TAGS.sub('', text or '').strip()


def line_kind(line, arabic_sub=True):
    """'strong' أو 'edge' أو ''."""
    t = plain(line)
    if not t:
        return ''
    if _STRONG_RE.search(t):
        return 'strong'
    if _EDGE_RE.search(t):
        return 'edge'
    # سطر لاتيني قصير وحده داخل ترجمة عربية (اسم فريق أو مزامن) — في الأطراف فقط
    if arabic_sub and not _ARABIC.search(t) and _LATIN_TAG.match(t) and len(t.split()) <= 3:
        return 'edge'
    return ''


def clean(cues, window_ms=10 * 60000, edge_cues=8):
    """يحذف أسطر الإعلانات (وليس السطر كله إذا كان معه حوار). يرجع (cues, عدد المحذوف)."""
    if not cues:
        return cues, 0
    end = max(c.end for c in cues)
    arabic_sub = sum(1 for c in cues[:200] if _ARABIC.search(c.text)) > min(len(cues), 200) * 0.5
    out, removed = [], 0
    n = len(cues)
    # لقطات فيها إعلان مؤكد: اللقطة الملاصقة لها (خلال 8 ثوانٍ) تُعامل كأنها في الأطراف
    strong_at = [any(line_kind(l, arabic_sub) == 'strong' for l in c.text.split('\n')) for c in cues]
    near_strong = [False] * n
    for i in range(n):
        if strong_at[i]:
            for j in (i - 1, i + 1):
                if 0 <= j < n and abs(cues[j].start - cues[i].start) < 8000:
                    near_strong[j] = True
    for i, c in enumerate(cues):
        edge = i < edge_cues or i >= n - edge_cues or c.start < window_ms or c.start > end - window_ms \
            or near_strong[i]
        lines = c.text.split('\n')
        kinds = [line_kind(l, arabic_sub) for l in lines]
        bad = [k == 'strong' or (k == 'edge' and edge) for k in kinds]
        if not any(bad):
            out.append(c)
            continue
        keep = [l for l, b in zip(lines, bad) if not b and plain(l)]
        if any(k == 'strong' for k in kinds):
            # مع سطر إعلان مؤكد: أسطر الإعلان المحتملة في نفس اللقطة إعلان أيضاً
            keep = [l for l in keep if not line_kind(l, arabic_sub)]
        # بقية سطر إعلان (اسم قصير بعد «ترجمة:» في السطر السابق) تُحذف معه
        if keep and any(k == 'strong' for k in kinds) and all(len(plain(l).split()) <= 4 for l in keep) \
                and (edge or not any(_ARABIC.search(plain(l)) and len(plain(l).split()) > 2 for l in keep)):
            keep = []
        removed += 1
        if keep:
            c.text = '\n'.join(keep)
            out.append(c)
    return out, removed
