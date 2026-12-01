# -*- coding: utf-8 -*-
"""Preset locations: name -> (latitude, longitude, utc_offset).

The order here is the authoritative index order used by the `city` setting.
Settings options are generated from this list, so indexes always match.
The last virtual entry ("مخصص") is appended by the UI, not stored here.

This is a plain text table (~50 bytes per city); adding more cities costs
only kilobytes and keeps the add-on fully offline — no network needed.
UTC offsets are standard-time values; use per-prayer minute adjustments or
the custom option if your country shifts for DST/Ramadan.
"""

CITIES = [
    # ---- السعودية ----
    ('الرياض', 24.7136, 46.6753, 3.0),
    ('مكة المكرمة', 21.3891, 39.8579, 3.0),
    ('المدينة المنورة', 24.5247, 39.5692, 3.0),
    ('جدة', 21.4858, 39.1925, 3.0),
    ('الدمام', 26.4207, 50.0888, 3.0),
    ('الخبر', 26.2794, 50.2083, 3.0),
    ('الظهران', 26.2886, 50.1500, 3.0),
    ('الأحساء (الهفوف)', 25.3833, 49.5833, 3.0),
    ('القطيف', 26.5196, 49.9962, 3.0),
    ('الجبيل', 27.0174, 49.6225, 3.0),
    ('الطائف', 21.2703, 40.4158, 3.0),
    ('بريدة', 26.3260, 43.9750, 3.0),
    ('عنيزة', 26.0843, 43.9935, 3.0),
    ('الرس', 25.8693, 43.4974, 3.0),
    ('حائل', 27.5114, 41.7208, 3.0),
    ('تبوك', 28.3838, 36.5550, 3.0),
    ('أبها', 18.2164, 42.5053, 3.0),
    ('خميس مشيط', 18.3000, 42.7297, 3.0),
    ('نجران', 17.4917, 44.1322, 3.0),
    ('جازان', 16.8892, 42.5611, 3.0),
    ('الباحة', 20.0129, 41.4677, 3.0),
    ('القنفذة', 19.1264, 41.0789, 3.0),
    ('ينبع', 24.0895, 38.0618, 3.0),
    ('عرعر', 30.9753, 41.0381, 3.0),
    ('سكاكا', 29.9697, 40.2064, 3.0),
    ('الخرج', 24.1554, 47.3346, 3.0),
    ('المجمعة', 25.9039, 45.3450, 3.0),
    ('الزلفي', 26.3010, 44.8160, 3.0),
    ('شقراء', 25.2434, 45.2527, 3.0),
    ('الدوادمي', 24.5074, 44.3923, 3.0),
    ('جلاجل', 25.3667, 45.3667, 3.0),
    # ---- الكويت ----
    ('الكويت', 29.3759, 47.9774, 3.0),
    # ---- قطر ----
    ('الدوحة', 25.2854, 51.5310, 3.0),
    # ---- البحرين ----
    ('المنامة', 26.2285, 50.5860, 3.0),
    ('المحرق', 26.2572, 50.6119, 3.0),
    # ---- الإمارات ----
    ('دبي', 25.2048, 55.2708, 4.0),
    ('أبوظبي', 24.4539, 54.3773, 4.0),
    ('الشارقة', 25.3463, 55.4209, 4.0),
    ('العين', 24.2075, 55.7447, 4.0),
    ('عجمان', 25.4052, 55.5136, 4.0),
    ('رأس الخيمة', 25.7895, 55.9432, 4.0),
    # ---- عُمان ----
    ('مسقط', 23.5880, 58.3829, 4.0),
    ('صلالة', 17.0151, 54.0924, 4.0),
    ('صحار', 24.3417, 56.7094, 4.0),
    # ---- اليمن ----
    ('صنعاء', 15.3694, 44.1910, 3.0),
    ('عدن', 12.7797, 45.0095, 3.0),
    ('تعز', 13.5795, 44.0209, 3.0),
    ('الحديدة', 14.7978, 42.9545, 3.0),
    # ---- العراق ----
    ('بغداد', 33.3152, 44.3661, 3.0),
    ('البصرة', 30.5085, 47.7804, 3.0),
    ('الموصل', 36.3350, 43.1189, 3.0),
    ('أربيل', 36.1901, 44.0091, 3.0),
    ('النجف', 31.9960, 44.3148, 3.0),
    ('كربلاء', 32.6160, 44.0242, 3.0),
    # ---- الأردن ----
    ('عمّان', 31.9454, 35.9284, 3.0),
    ('الزرقاء', 32.0727, 36.0888, 3.0),
    ('إربد', 32.5556, 35.8500, 3.0),
    # ---- فلسطين ----
    ('القدس', 31.7683, 35.2137, 2.0),
    ('غزة', 31.5017, 34.4668, 2.0),
    ('رام الله', 31.9038, 35.2034, 2.0),
    ('نابلس', 32.2211, 35.2544, 2.0),
    ('الخليل', 31.5326, 35.0998, 2.0),
    # ---- لبنان ----
    ('بيروت', 33.8938, 35.5018, 2.0),
    ('طرابلس (لبنان)', 34.4367, 35.8497, 2.0),
    ('صيدا', 33.5571, 35.3729, 2.0),
    # ---- سوريا ----
    ('دمشق', 33.5138, 36.2765, 3.0),
    ('حلب', 36.2021, 37.1343, 3.0),
    ('حمص', 34.7324, 36.7137, 3.0),
    ('اللاذقية', 35.5317, 35.7915, 3.0),
    # ---- مصر ----
    ('القاهرة', 30.0444, 31.2357, 2.0),
    ('الإسكندرية', 31.2001, 29.9187, 2.0),
    ('الجيزة', 30.0131, 31.2089, 2.0),
    ('المنصورة', 31.0409, 31.3785, 2.0),
    ('طنطا', 30.7865, 31.0004, 2.0),
    ('بورسعيد', 31.2653, 32.3019, 2.0),
    ('الأقصر', 25.6872, 32.6396, 2.0),
    ('أسوان', 24.0889, 32.8998, 2.0),
    # ---- السودان ----
    ('الخرطوم', 15.5007, 32.5599, 2.0),
    ('أم درمان', 15.6445, 32.4777, 2.0),
    ('بورتسودان', 19.6175, 37.2164, 2.0),
    # ---- ليبيا ----
    ('طرابلس (ليبيا)', 32.8872, 13.1913, 2.0),
    ('بنغازي', 32.1167, 20.0686, 2.0),
    ('مصراتة', 32.3754, 15.0925, 2.0),
    # ---- تونس ----
    ('تونس', 36.8065, 10.1815, 1.0),
    ('صفاقس', 34.7406, 10.7603, 1.0),
    ('سوسة', 35.8256, 10.6084, 1.0),
    # ---- الجزائر ----
    ('الجزائر', 36.7538, 3.0588, 1.0),
    ('وهران', 35.6969, -0.6331, 1.0),
    ('قسنطينة', 36.3650, 6.6147, 1.0),
    ('عنابة', 36.9000, 7.7667, 1.0),
    # ---- المغرب ----
    ('الرباط', 34.0209, -6.8416, 1.0),
    ('الدار البيضاء', 33.5731, -7.5898, 1.0),
    ('مراكش', 31.6295, -7.9811, 1.0),
    ('فاس', 34.0181, -5.0078, 1.0),
    ('طنجة', 35.7595, -5.8340, 1.0),
    ('أكادير', 30.4278, -9.5981, 1.0),
    # ---- موريتانيا ----
    ('نواكشوط', 18.0735, -15.9582, 0.0),
    # ---- الصومال ----
    ('مقديشو', 2.0469, 45.3182, 3.0),
    ('هرجيسا', 9.5600, 44.0650, 3.0),
    # ---- جيبوتي ----
    ('جيبوتي', 11.5721, 43.1456, 3.0),
    # ---- جزر القمر ----
    ('موروني', -11.7042, 43.2402, 3.0),
]

CUSTOM_INDEX = len(CITIES)  # the "custom" option sits right after the first presets (101)

EN_NAMES = [
    'Riyadh', 'Makkah', 'Madinah', 'Jeddah', 'Dammam', 'Khobar',
    'Dhahran', 'Al-Ahsa (Hofuf)', 'Qatif', 'Jubail', 'Taif', 'Buraydah',
    'Unaizah', 'Ar Rass', 'Hail', 'Tabuk', 'Abha', 'Khamis Mushait',
    'Najran', 'Jazan', 'Al Baha', 'Al Qunfudhah', 'Yanbu', 'Arar',
    'Sakaka', 'Al Kharj', "Al Majma'ah", 'Az Zulfi', 'Shaqra', 'Ad Dawadmi',
    'Jalajil', 'Kuwait City', 'Doha', 'Manama', 'Muharraq', 'Dubai',
    'Abu Dhabi', 'Sharjah', 'Al Ain', 'Ajman', 'Ras Al Khaimah', 'Muscat',
    'Salalah', 'Sohar', 'Sanaa', 'Aden', 'Taiz', 'Hodeidah',
    'Baghdad', 'Basra', 'Mosul', 'Erbil', 'Najaf', 'Karbala',
    'Amman', 'Zarqa', 'Irbid', 'Jerusalem (Al-Quds)', 'Gaza', 'Ramallah',
    'Nablus', 'Hebron', 'Beirut', 'Tripoli (Lebanon)', 'Sidon', 'Damascus',
    'Aleppo', 'Homs', 'Latakia', 'Cairo', 'Alexandria', 'Giza',
    'Mansoura', 'Tanta', 'Port Said', 'Luxor', 'Aswan', 'Khartoum',
    'Omdurman', 'Port Sudan', 'Tripoli (Libya)', 'Benghazi', 'Misrata', 'Tunis',
    'Sfax', 'Sousse', 'Algiers', 'Oran', 'Constantine', 'Annaba',
    'Rabat', 'Casablanca', 'Marrakesh', 'Fez', 'Tangier', 'Agadir',
    'Nouakchott', 'Mogadishu', 'Hargeisa', 'Djibouti', 'Moroni',
]

# Added with the languages (1.5.0). They come after the custom slot so the
# indexes saved by older versions keep pointing at the same places.
EXTRA = [
    ('كراتشي', 'Karachi', 24.8607, 67.0011, 5.0),
    ('لاهور', 'Lahore', 31.5204, 74.3587, 5.0),
    ('إسلام آباد', 'Islamabad', 33.6844, 73.0479, 5.0),
    ('فيصل آباد', 'Faisalabad', 31.4504, 73.135, 5.0),
    ('بيشاور', 'Peshawar', 34.0151, 71.5249, 5.0),
    ('كويتا', 'Quetta', 30.1798, 66.975, 5.0),
    ('طهران', 'Tehran', 35.6892, 51.389, 3.5),
    ('مشهد', 'Mashhad', 36.2605, 59.6168, 3.5),
    ('أصفهان', 'Isfahan', 32.6546, 51.668, 3.5),
    ('شيراز', 'Shiraz', 29.5918, 52.5837, 3.5),
    ('تبريز', 'Tabriz', 38.0962, 46.2738, 3.5),
    ('إسطنبول', 'Istanbul', 41.0082, 28.9784, 3.0),
    ('أنقرة', 'Ankara', 39.9334, 32.8597, 3.0),
    ('إزمير', 'Izmir', 38.4237, 27.1428, 3.0),
    ('بورصة', 'Bursa', 40.1885, 29.061, 3.0),
    ('قونية', 'Konya', 37.8746, 32.4932, 3.0),
    ('جاكرتا', 'Jakarta', -6.2088, 106.8456, 7.0),
    ('سورابايا', 'Surabaya', -7.2575, 112.7521, 7.0),
    ('باندونغ', 'Bandung', -6.9175, 107.6191, 7.0),
    ('يوغياكارتا', 'Yogyakarta', -7.7956, 110.3695, 7.0),
    ('ميدان', 'Medan', 3.5952, 98.6722, 7.0),
    ('مكاسر', 'Makassar', -5.1477, 119.4327, 8.0),
    ('كوالالمبور', 'Kuala Lumpur', 3.139, 101.6869, 8.0),
    ('جوهور بهرو', 'Johor Bahru', 1.4927, 103.7414, 8.0),
    ('جورج تاون', 'George Town (Penang)', 5.4141, 100.3288, 8.0),
    ('كوتا بهارو', 'Kota Bharu', 6.1254, 102.2381, 8.0),
    ('كوتا كينابالو', 'Kota Kinabalu', 5.9804, 116.0735, 8.0),
    ('باريس', 'Paris', 48.8566, 2.3522, 1.0),
    ('مرسيليا', 'Marseille', 43.2965, 5.3698, 1.0),
    ('ليون', 'Lyon', 45.764, 4.8357, 1.0),
    ('لندن', 'London', 51.5074, -0.1278, 0.0),
    ('بكين', 'Beijing', 39.9042, 116.4074, 8.0),
    ('شنغهاي', 'Shanghai', 31.2304, 121.4737, 8.0),
    ('قوانغتشو', 'Guangzhou', 23.1291, 113.2644, 8.0),
    ('لانتشو', 'Lanzhou', 36.0611, 103.8343, 8.0),
    ('شينينغ', 'Xining', 36.6171, 101.7782, 8.0),
    ('أورومتشي', 'Urumqi', 43.8256, 87.6168, 8.0),
]



def _entry(city_index):
    """(arabic, english, lat, lon, utc) for a preset index, or None for custom."""
    try:
        i = int(city_index)
    except (TypeError, ValueError):
        i = 0
    if 0 <= i < len(CITIES):
        ar, la, lo, tz = CITIES[i]
        return ar, EN_NAMES[i], la, lo, tz
    j = i - CUSTOM_INDEX - 1
    if 0 <= j < len(EXTRA):
        return EXTRA[j]
    return None


def all_presets():
    """[(index, arabic, english)] in the order shown in the settings."""
    out = [(i, CITIES[i][0], EN_NAMES[i]) for i in range(len(CITIES))]
    out += [(CUSTOM_INDEX + 1 + j, e[0], e[1]) for j, e in enumerate(EXTRA)]
    return out


def resolve(city_index, manual_lat, manual_lon, manual_utc):
    """Return (lat, lon, utc). Use the preset unless 'custom' is selected."""
    e = _entry(city_index)
    if e:
        return e[2], e[3], e[4]

    def _f(v, d):
        try:
            return float(v)
        except (TypeError, ValueError):
            return d
    return _f(manual_lat, 24.7136), _f(manual_lon, 46.6753), _f(manual_utc, 3.0)


def name_of(city_index, manual_name, code=None):
    """City name in the viewer's language (Arabic script for ar/ur/fa, Latin for the rest)."""
    from resources.lib.core import i18n
    code = code or i18n.lang()
    e = _entry(city_index)
    if e:
        return e[0] if code in i18n.RTL else e[1]
    return manual_name or i18n.tr('my_city', code)
