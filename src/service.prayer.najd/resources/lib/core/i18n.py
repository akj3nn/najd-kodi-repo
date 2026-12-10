# -*- coding: utf-8 -*-
"""All on-screen text of the add-on, in every supported language, kept inside the add-on.

Nothing is fetched from anywhere: the tables below ship with the add-on.
The language is the one picked in the add-on settings (`ui_lang`); on "automatic"
it follows Kodi's interface language when that language is one of ours, and
English otherwise (the first time the board opens, the viewer is asked instead).
"""
import time

LANGS = ('ar', 'en', 'ur', 'fa', 'tr', 'id', 'ms', 'fr', 'zh')
RTL = ('ar', 'ur', 'fa')
CLOCK12 = ('ar', 'en', 'ur')            # the others read prayer times on a 24-hour clock
NATIVE = {'ar': 'العربية', 'en': 'English', 'ur': 'اردو', 'fa': 'فارسی', 'tr': 'Türkçe',
          'id': 'Bahasa Indonesia', 'ms': 'Bahasa Melayu', 'fr': 'Français', 'zh': '中文'}
ENGLISH_NAME = {'ar': 'Arabic', 'en': 'English', 'ur': 'Urdu', 'fa': 'Persian', 'tr': 'Turkish',
                'id': 'Indonesian', 'ms': 'Malay', 'fr': 'French', 'zh': 'Chinese'}


def _t(*values):
    return dict(zip(LANGS, values))


T = {
    # prayer names (jumuah = Friday noon prayer)
    'fajr': _t('الفجر', 'Fajr', 'فجر', 'صبح', 'Sabah', 'Subuh', 'Subuh', 'Fajr', '晨礼'),
    'sunrise': _t('الشروق', 'Sunrise', 'طلوعِ آفتاب', 'طلوع آفتاب', 'Güneş', 'Terbit', 'Syuruk', 'Lever du soleil', '日出'),
    'dhuhr': _t('الظهر', 'Dhuhr', 'ظہر', 'ظهر', 'Öğle', 'Zuhur', 'Zohor', 'Dhuhr', '晌礼'),
    'jumuah': _t('الجمعة', "Jumu'ah", 'جمعہ', 'جمعه', 'Cuma', 'Jumat', 'Jumaat', "Joumou'a", '主麻'),
    'asr': _t('العصر', 'Asr', 'عصر', 'عصر', 'İkindi', 'Asar', 'Asar', 'Asr', '晡礼'),
    'maghrib': _t('المغرب', 'Maghrib', 'مغرب', 'مغرب', 'Akşam', 'Magrib', 'Maghrib', 'Maghrib', '昏礼'),
    'isha': _t('العشاء', 'Isha', 'عشاء', 'عشا', 'Yatsı', 'Isya', 'Isyak', 'Icha', '宵礼'),

    'app': _t('مواقيت نجد', 'Najd Prayer Times', 'نجد اوقاتِ نماز', 'اوقات نماز نجد', 'Necd Namaz Vakitleri',
              'Jadwal Salat Najd', 'Waktu Solat Najd', 'Horaires de prière Najd', '纳季德礼拜时间'),
    # حالة الجو في شاشة التوقف
    'wx_clear': _t('صحو', 'Clear', 'صاف', 'صاف', 'Açık', 'Cerah', 'Cerah', 'Dégagé', '晴'),
    'wx_partly': _t('غائم جزئياً', 'Partly cloudy', 'جزوی ابر آلود', 'نیمه‌ابری', 'Parçalı bulutlu',
                    'Berawan sebagian', 'Berawan separa', 'Partiellement nuageux', '多云'),
    'wx_cloudy': _t('غائم', 'Cloudy', 'ابر آلود', 'ابری', 'Bulutlu', 'Berawan', 'Berawan', 'Nuageux', '阴'),
    'wx_fog': _t('ضباب', 'Fog', 'دھند', 'مه', 'Sisli', 'Berkabut', 'Berkabus', 'Brouillard', '雾'),
    'wx_dust': _t('غبار', 'Dust', 'گرد و غبار', 'گرد و خاک', 'Toz', 'Berdebu', 'Berdebu', 'Poussière', '沙尘'),
    'wx_drizzle': _t('رذاذ', 'Drizzle', 'بوندا باندی', 'نم‌نم باران', 'Çisenti', 'Gerimis', 'Gerimis', 'Bruine', '毛毛雨'),
    'wx_rain': _t('ممطر', 'Rain', 'بارش', 'بارانی', 'Yağmurlu', 'Hujan', 'Hujan', 'Pluie', '雨'),
    'wx_storm': _t('عاصفة رعدية', 'Thunderstorm', 'آندھی اور گرج', 'رعد و برق', 'Gök gürültülü fırtına',
                   'Badai petir', 'Ribut petir', 'Orage', '雷暴'),
    'wx_snow': _t('ثلج', 'Snow', 'برف باری', 'برفی', 'Karlı', 'Salju', 'Salji', 'Neige', '雪'),
    'next_prayer': _t('الصلاة القادمة', 'Next prayer', 'اگلی نماز', 'نماز بعدی', 'Sıradaki namaz',
                      'Salat berikutnya', 'Solat seterusnya', 'Prochaine prière', '下一次礼拜'),
    'today': _t('اليوم', 'Today', 'آج', 'امروز', 'Bugün', 'Hari ini', 'Hari ini', "Aujourd'hui", '今天'),
    'tomorrow': _t('غداً', 'Tomorrow', 'کل', 'فردا', 'Yarın', 'Besok', 'Esok', 'Demain', '明天'),
    'adhan_in': _t('يُرفع أذان {name} بعد', '{name} adhan in', '{name} کی اذان میں باقی', 'تا اذان {name}',
                   '{name} ezanına kalan', 'Azan {name} dalam', 'Azan {name} dalam', 'Adhan de {name} dans',
                   '距{name}宣礼还有'),
    'since': _t('منذ أذان {name}  {hm}', 'Since {name} adhan  {hm}', '{name} کی اذان کو  {hm}',
                'از اذان {name}  {hm}', '{name} ezanından beri  {hm}', 'Sejak azan {name}  {hm}',
                'Sejak azan {name}  {hm}', "Depuis l'adhan de {name}  {hm}", '{name}宣礼已过  {hm}'),

    # the looks of the counter over the video
    'countdown': _t('باقي على {name}  {hms}', '{name} in  {hms}', '{name} میں باقی  {hms}', 'تا {name}  {hms}',
                    '{name} vaktine  {hms}', '{name} dalam  {hms}', '{name} dalam  {hms}', '{name} dans  {hms}',
                    '距{name}  {hms}'),
    'short': _t('{name} {time}  •  بعد {hm}', '{name} {time}  •  in {hm}', '{name} {time}  •  {hm} میں',
                '{name} {time}  •  {hm} دیگر', '{name} {time}  •  {hm} sonra', '{name} {time}  •  {hm} lagi',
                '{name} {time}  •  {hm} lagi', '{name} {time}  •  dans {hm}', '{name} {time}  •  还有 {hm}'),
    'time_only': _t('صلاة {name} {time}', '{name} prayer {time}', 'نمازِ {name} {time}', 'نماز {name} {time}',
                    '{name} namazı {time}', 'Salat {name} {time}', 'Solat {name} {time}', 'Prière de {name} {time}',
                    '{name} {time}'),
    'full': _t('وقت صلاة {name} {time}  •  {when}', '{name} prayer at {time}  •  {when}',
               'نمازِ {name} کا وقت {time}  •  {when}', 'وقت نماز {name} {time}  •  {when}',
               '{name} namazı {time}  •  {when}', 'Waktu salat {name} {time}  •  {when}',
               'Waktu solat {name} {time}  •  {when}', 'Prière de {name} à {time}  •  {when}',
               '{name}时间 {time}  •  {when}'),
    'adhan_after': _t('يحين الأذان بعد {dur}', 'adhan in {dur}', 'اذان {dur} میں', 'اذان {dur} دیگر',
                      'ezana {dur} var', 'azan {dur} lagi', 'azan dalam {dur}', 'adhan dans {dur}', '{dur}后宣礼'),
    'adhan_soon': _t('يحين الأذان بعد أقل من دقيقة', 'adhan in under a minute', 'اذان ایک منٹ سے کم میں',
                     'اذان کمتر از یک دقیقه دیگر', 'ezana bir dakikadan az var', 'azan kurang dari semenit lagi',
                     'azan dalam masa kurang seminit', "adhan dans moins d'une minute", '不到一分钟后宣礼'),
    'in_dur': _t('بعد {dur}', 'in {dur}', '{dur} میں', '{dur} دیگر', '{dur} sonra', '{dur} lagi', 'dalam {dur}',
                 'dans {dur}', '{dur}后'),
    'in_soon': _t('بعد أقل من دقيقة', 'in under a minute', 'ایک منٹ سے کم میں', 'کمتر از یک دقیقه',
                  'bir dakikadan az', 'kurang dari semenit', 'kurang seminit', "dans moins d'une minute", '不到一分钟'),
    'badge': _t('{name} بعد {hms}', '{name} in {hms}', '{name} میں {hms}', 'تا {name} {hms}', '{name} {hms}',
                '{name} {hms}', '{name} {hms}', '{name} dans {hms}', '{name} {hms}'),

    # board buttons and headings
    'settings': _t('الإعدادات', 'Settings', 'ترتیبات', 'تنظیمات', 'Ayarlar', 'Pengaturan', 'Tetapan',
                   'Paramètres', '设置'),
    'week': _t('مواقيت الأسبوع', 'This week', 'ہفتے کے اوقات', 'اوقات هفته', 'Bu hafta',
               'Minggu ini', 'Minggu ini', 'Semaine', '本周时间'),
    'close': _t('إغلاق', 'Close', 'بند کریں', 'بستن', 'Kapat', 'Tutup', 'Tutup', 'Fermer', '关闭'),
    'ok': _t('حسناً', 'OK', 'ٹھیک ہے', 'باشه', 'Tamam', 'OK', 'OK', 'OK', '确定'),
    'my_city': _t('مدينتي', 'My city', 'میرا شہر', 'شهر من', 'Şehrim', 'Kota saya', 'Bandar saya', 'Ma ville', '我的城市'),

    # screensaver
    'brightness': _t('السطوع  {n} بالمئة', 'Brightness  {n}%', 'چمک  {n}%', 'روشنایی  {n}٪', 'Parlaklık  %{n}',
                     'Kecerahan  {n}%', 'Kecerahan  {n}%', 'Luminosité  {n} %', '亮度  {n}%'),
    'brightness_hint': _t('الأعلى والأسفل للتغيير   •   موافق للحفظ   •   رجوع للإلغاء',
                          'Up/Down to change   •   OK to save   •   Back to cancel',
                          'تبدیلی کے لیے اوپر/نیچے   •   محفوظ کرنے کے لیے OK   •   منسوخ کے لیے واپس',
                          'بالا/پایین برای تغییر   •   OK برای ذخیره   •   بازگشت برای لغو',
                          'Değiştirmek için Yukarı/Aşağı   •   Kaydetmek için Tamam   •   İptal için Geri',
                          'Atas/Bawah untuk mengubah   •   OK untuk menyimpan   •   Kembali untuk batal',
                          'Atas/Bawah untuk ubah   •   OK untuk simpan   •   Kembali untuk batal',
                          'Haut/Bas pour régler   •   OK pour enregistrer   •   Retour pour annuler',
                          '上/下 调节   •   确定 保存   •   返回 取消'),
    'brightness_saved': _t('حُفظ سطوع شاشة التوقف: {n}%', 'Screensaver brightness saved: {n}%',
                           'اسکرین سیور کی چمک محفوظ: {n}%', 'روشنایی محافظ صفحه ذخیره شد: {n}٪',
                           'Ekran koruyucu parlaklığı kaydedildi: %{n}', 'Kecerahan screensaver disimpan: {n}%',
                           'Kecerahan penyelamat skrin disimpan: {n}%',
                           "Luminosité de l'écran de veille enregistrée : {n} %", '屏保亮度已保存：{n}%'),
    'saver_set': _t('أصبحت شاشة التوقف «مواقيت نجد»', 'Najd Prayer Times is now the screensaver',
                    'اب اسکرین سیور «نجد اوقاتِ نماز» ہے', 'محافظ صفحه اکنون «اوقات نماز نجد» است',
                    'Ekran koruyucu artık Necd Namaz Vakitleri', 'Screensaver sekarang Jadwal Salat Najd',
                    'Penyelamat skrin kini Waktu Solat Najd', "L'écran de veille est maintenant Horaires de prière Najd",
                    '屏保已设为纳季德礼拜时间'),
    'saver_set_fail': _t('تعذّر تغيير شاشة التوقف', "Couldn't change the screensaver", 'اسکرین سیور تبدیل نہیں ہو سکا',
                         'تغییر محافظ صفحه ممکن نشد', 'Ekran koruyucu değiştirilemedi', 'Gagal mengubah screensaver',
                         'Gagal menukar penyelamat skrin', "Impossible de changer l'écran de veille", '无法更改屏保'),

    # notifications and the adhan popup
    'time_for_prayer': _t('حان الآن وقت صلاة {name}', "It's time for {name} prayer", 'نمازِ {name} کا وقت ہو گیا',
                          'وقت نماز {name} فرا رسید', '{name} namazı vakti girdi', 'Telah masuk waktu salat {name}',
                          'Telah masuk waktu solat {name}', "C'est l'heure de la prière de {name}", '{name}时间到了'),
    'time_for': _t('حان الآن وقت {name}', "It's time for {name}", '{name} کا وقت ہو گیا', 'وقت {name} فرا رسید',
                   '{name} vakti girdi', 'Waktu {name} telah tiba', 'Waktu {name} telah tiba',
                   "C'est l'heure de {name}", '{name}时间到了'),
    'reminder': _t('باقي {n} دقيقة على صلاة {name}', '{n} minutes until {name}', '{name} میں {n} منٹ باقی',
                   '{n} دقیقه تا نماز {name}', '{name} namazına {n} dakika kaldı', '{n} menit lagi menuju {name}',
                   '{n} minit lagi ke waktu {name}', '{name} dans {n} minutes', '距{name}还有{n}分钟'),
    'lead_reminder': _t('تذكير — بعد {n} دقيقة', 'Reminder — in {n} minutes', 'یاد دہانی — {n} منٹ میں',
                        'یادآوری — {n} دقیقه دیگر', 'Hatırlatma — {n} dakika sonra', 'Pengingat — {n} menit lagi',
                        'Peringatan — dalam {n} minit', 'Rappel — dans {n} minutes', '提醒 — {n}分钟后'),
    'lead_now': _t('حان الآن وقت صلاة', 'Time for prayer', 'نماز کا وقت', 'وقت نماز', 'Namaz vakti',
                   'Waktu salat', 'Waktu solat', "L'heure de la prière", '礼拜时间到'),
    'paused_msg': _t('تم إيقاف الفيلم مؤقتاً.\nهل تريد تشغيل الأذان ثم إكمال الفيلم من نفس المكان؟',
                     'The video is paused.\nPlay the adhan, then resume from the same spot?',
                     'ویڈیو روک دی گئی ہے۔\nکیا اذان چلا کر ویڈیو وہیں سے جاری کریں؟',
                     'ویدیو متوقف شد.\nاذان پخش شود و سپس ویدیو از همان‌جا ادامه یابد؟',
                     'Video duraklatıldı.\nEzan okunsun, sonra video kaldığı yerden devam etsin mi?',
                     'Video dijeda.\nPutar azan lalu lanjutkan video dari posisi yang sama?',
                     'Video dijeda.\nMainkan azan, kemudian sambung video dari tempat yang sama?',
                     "La vidéo est en pause.\nJouer l'adhan puis reprendre au même endroit ?",
                     '视频已暂停。\n播放宣礼后从原处继续播放吗？'),
    'keep_paused': _t('إبقاء الفيلم متوقفاً', 'Keep paused', 'رکا رہنے دیں', 'متوقف بماند', 'Duraklatılmış kalsın',
                      'Tetap jeda', 'Kekal dijeda', 'Laisser en pause', '保持暂停'),
    'resume': _t('متابعة الفيلم', 'Resume video', 'ویڈیو جاری رکھیں', 'ادامه ویدیو', 'Videoya devam',
                 'Lanjutkan video', 'Sambung video', 'Reprendre la vidéo', '继续播放'),
    'play_adhan': _t('تشغيل الأذان', 'Play adhan', 'اذان چلائیں', 'پخش اذان', 'Ezanı oku', 'Putar azan',
                     'Mainkan azan', "Jouer l'adhan", '播放宣礼'),
    'next_left': _t('الصلاة القادمة: {name}  —  متبقٍ {hm}', 'Next prayer: {name}  —  {hm} left',
                    'اگلی نماز: {name}  —  {hm} باقی', 'نماز بعدی: {name}  —  {hm} مانده',
                    'Sıradaki namaz: {name}  —  {hm} kaldı', 'Salat berikutnya: {name}  —  {hm} lagi',
                    'Solat seterusnya: {name}  —  {hm} lagi', 'Prochaine prière : {name}  —  dans {hm}',
                    '下一次礼拜：{name}  —  还有 {hm}'),
    'no_next': _t('تعذّر تحديد الصلاة القادمة؛ راجع الإعدادات.', "Couldn't find the next prayer. Check the settings.",
                  'اگلی نماز معلوم نہیں ہو سکی۔ ترتیبات دیکھیں۔', 'نماز بعدی پیدا نشد؛ تنظیمات را بررسی کنید.',
                  'Sıradaki namaz bulunamadı. Ayarları kontrol edin.',
                  'Salat berikutnya tidak ditemukan. Periksa pengaturan.',
                  'Solat seterusnya tidak dapat ditentukan. Semak tetapan.',
                  'Prochaine prière introuvable. Vérifiez les paramètres.', '无法确定下一次礼拜，请检查设置。'),
    'pick_language': _t('اختر اللغة', 'Choose a language', 'زبان منتخب کریں', 'زبان را انتخاب کنید', 'Dil seçin',
                        'Pilih bahasa', 'Pilih bahasa', 'Choisissez une langue', '选择语言'),

    # calendar
    'am': _t('ص', 'AM', 'AM', '', '', '', '', '', ''),
    'pm': _t('م', 'PM', 'PM', '', '', '', '', '', ''),
    'hijri_date': _t('{wd}  {d} {m} {y} هـ', '{wd}  {d} {m} {y} AH', '{wd}  {d} {m} {y}ھ', '{wd}  {d} {m} {y} ق',
                     '{d} {m} {y}  {wd}', '{wd}, {d} {m} {y} H', '{wd}, {d} {m} {y} H', '{wd} {d} {m} {y} AH',
                     '伊斯兰历{y}年{m}{d}日  {wd}'),
    'hijri_short': _t('{d} {m} {y} هـ', '{d} {m} {y} AH', '{d} {m} {y}ھ', '{d} {m} {y} ق', '{d} {m} {y}',
                      '{d} {m} {y} H', '{d} {m} {y} H', '{d} {m} {y} AH', '伊斯兰历{y}年{m}{d}日'),
    'greg_date': _t('{d} {m} {y} م', '{d} {m} {y}', '{d} {m} {y}ء', '{d} {m} {y} م', '{d} {m} {y}',
                    '{d} {m} {y}', '{d} {m} {y}', '{d} {m} {y}', '{y}年{m}{d}日'),
}

HIJRI_MONTHS = _t(
    ['محرّم', 'صفر', 'ربيع الأول', 'ربيع الآخر', 'جمادى الأولى', 'جمادى الآخرة', 'رجب', 'شعبان', 'رمضان',
     'شوّال', 'ذو القعدة', 'ذو الحجة'],
    ['Muharram', 'Safar', "Rabi' al-Awwal", "Rabi' al-Thani", 'Jumada al-Ula', 'Jumada al-Akhirah', 'Rajab',
     "Sha'ban", 'Ramadan', 'Shawwal', "Dhu al-Qa'dah", 'Dhu al-Hijjah'],
    ['محرم', 'صفر', 'ربیع الاول', 'ربیع الثانی', 'جمادی الاول', 'جمادی الثانی', 'رجب', 'شعبان', 'رمضان',
     'شوال', 'ذوالقعدہ', 'ذوالحجہ'],
    ['محرم', 'صفر', 'ربیع‌الاول', 'ربیع‌الثانی', 'جمادی‌الاول', 'جمادی‌الثانی', 'رجب', 'شعبان', 'رمضان',
     'شوال', 'ذی‌القعده', 'ذی‌الحجه'],
    ['Muharrem', 'Safer', 'Rebiülevvel', 'Rebiülahir', 'Cemaziyelevvel', 'Cemaziyelahir', 'Recep', 'Şaban',
     'Ramazan', 'Şevval', 'Zilkade', 'Zilhicce'],
    ['Muharram', 'Safar', 'Rabiul Awal', 'Rabiul Akhir', 'Jumadil Awal', 'Jumadil Akhir', 'Rajab', 'Syakban',
     'Ramadan', 'Syawal', 'Zulkaidah', 'Zulhijah'],
    ['Muharam', 'Safar', 'Rabiulawal', 'Rabiulakhir', 'Jamadilawal', 'Jamadilakhir', 'Rejab', 'Syaaban',
     'Ramadan', 'Syawal', 'Zulkaedah', 'Zulhijah'],
    ['Mouharram', 'Safar', 'Rabia al-awal', 'Rabia ath-thani', 'Joumada al-oula', 'Joumada ath-thania', 'Rajab',
     'Chaabane', 'Ramadan', 'Chawwal', "Dhou al-qi'da", 'Dhou al-hijja'],
    ['1月', '2月', '3月', '4月', '5月', '6月', '7月', '8月', '9月', '10月', '11月', '12月'],
)
GREG_MONTHS = _t(
    ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر'],
    ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October',
     'November', 'December'],
    ['جنوری', 'فروری', 'مارچ', 'اپریل', 'مئی', 'جون', 'جولائی', 'اگست', 'ستمبر', 'اکتوبر', 'نومبر', 'دسمبر'],
    ['ژانویه', 'فوریه', 'مارس', 'آوریل', 'مه', 'ژوئن', 'ژوئیه', 'اوت', 'سپتامبر', 'اکتبر', 'نوامبر', 'دسامبر'],
    ['Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran', 'Temmuz', 'Ağustos', 'Eylül', 'Ekim', 'Kasım', 'Aralık'],
    ['Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni', 'Juli', 'Agustus', 'September', 'Oktober',
     'November', 'Desember'],
    ['Januari', 'Februari', 'Mac', 'April', 'Mei', 'Jun', 'Julai', 'Ogos', 'September', 'Oktober', 'November',
     'Disember'],
    ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre',
     'décembre'],
    ['1月', '2月', '3月', '4月', '5月', '6月', '7月', '8月', '9月', '10月', '11月', '12月'],
)
WEEKDAYS = _t(  # Monday first, like datetime.weekday()
    ['الإثنين', 'الثلاثاء', 'الأربعاء', 'الخميس', 'الجمعة', 'السبت', 'الأحد'],
    ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'],
    ['پیر', 'منگل', 'بدھ', 'جمعرات', 'جمعہ', 'ہفتہ', 'اتوار'],
    ['دوشنبه', 'سه‌شنبه', 'چهارشنبه', 'پنجشنبه', 'جمعه', 'شنبه', 'یکشنبه'],
    ['Pazartesi', 'Salı', 'Çarşamba', 'Perşembe', 'Cuma', 'Cumartesi', 'Pazar'],
    ['Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat', 'Sabtu', 'Minggu'],
    ['Isnin', 'Selasa', 'Rabu', 'Khamis', 'Jumaat', 'Sabtu', 'Ahad'],
    ['lundi', 'mardi', 'mercredi', 'jeudi', 'vendredi', 'samedi', 'dimanche'],
    ['星期一', '星期二', '星期三', '星期四', '星期五', '星期六', '星期日'],
)

# ---------------------------------------------------------------- which language
_cache = {'lang': None, 'at': 0.0}


def kodi_lang():
    """Kodi's interface language as one of ours, or None when Kodi uses another one."""
    try:
        import xbmc
        code = (xbmc.getLanguage(xbmc.ISO_639_1) or '').lower()[:2]
    except Exception:
        return None
    return code if code in LANGS else None


def chosen(addon=None):
    """The language picked in the settings, or None for "automatic"."""
    try:
        if addon is None:
            import xbmcaddon
            addon = xbmcaddon.Addon('service.prayer.najd')
        i = int(addon.getSetting('ui_lang') or 0)
    except Exception:
        i = 0
    return LANGS[i - 1] if 1 <= i <= len(LANGS) else None


def lang(addon=None):
    now = time.time()
    if addon is None and _cache['lang'] and now - _cache['at'] < 20:
        return _cache['lang']
    code = chosen(addon) or kodi_lang() or 'en'
    _cache['lang'], _cache['at'] = code, now
    return code


def refresh():
    _cache['lang'] = None


def is_rtl(code=None):
    return (code or lang()) in RTL


def tr(key, code=None, **kw):
    code = code or lang()
    text = T[key].get(code) or T[key]['en']
    return text.format(**kw) if kw else text


# ---------------------------------------------------------------- formatting helpers
def prayer_name(key, dt=None, code=None):
    """Display name; on Friday the Dhuhr prayer is Jumu'ah."""
    if key == 'dhuhr' and dt is not None and dt.weekday() == 4:
        key = 'jumuah'
    return tr(key, code)


def clock(dt, code=None):
    """(hh:mm, am/pm) — 12-hour for Arabic, English and Urdu, 24-hour for the rest."""
    code = code or lang()
    if code in CLOCK12:
        return dt.strftime('%I:%M'), tr('am' if dt.hour < 12 else 'pm', code)
    return dt.strftime('%H:%M'), ''


def time_str(dt, code=None):
    hhmm, ap = clock(dt, code)
    return ('%s %s' % (hhmm, ap)) if ap else hhmm


def _ar_count(n, one, two, few, many):
    if n == 1:
        return one
    if n == 2:
        return two
    return '%d %s' % (n, few if 3 <= n <= 10 else many)


def duration(total, code=None):
    """Seconds -> "8 hours 40 minutes" in words (whole minutes); '' under a minute."""
    code = code or lang()
    h, m = divmod(max(0, int(total)) // 60, 60)
    if code == 'ar':
        parts = []
        if h:
            parts.append(_ar_count(h, 'ساعة', 'ساعتين', 'ساعات', 'ساعة'))
        if m:
            parts.append(_ar_count(m, 'دقيقة', 'دقيقتين', 'دقائق', 'دقيقة'))
        return ' و'.join(parts)
    units = {
        'en': (('hour', 'hours'), ('minute', 'minutes'), ' '),
        'ur': (('گھنٹہ', 'گھنٹے'), ('منٹ', 'منٹ'), ' '),
        'fa': (('ساعت', 'ساعت'), ('دقیقه', 'دقیقه'), ' و '),
        'tr': (('saat', 'saat'), ('dakika', 'dakika'), ' '),
        'id': (('jam', 'jam'), ('menit', 'menit'), ' '),
        'ms': (('jam', 'jam'), ('minit', 'minit'), ' '),
        'fr': (('heure', 'heures'), ('minute', 'minutes'), ' '),
    }
    if code == 'zh':
        return ('%d小时' % h if h else '') + ('%d分钟' % m if m else '')
    (h1, hn), (m1, mn), sep = units.get(code, units['en'])
    parts = []
    if h:
        parts.append('%d %s' % (h, h1 if h == 1 else hn))
    if m:
        parts.append('%d %s' % (m, m1 if m == 1 else mn))
    return sep.join(parts)


def hijri_date(hy, hm, hd, weekday=None, code=None):
    code = code or lang()
    month = HIJRI_MONTHS[code][(hm - 1) % 12]
    if weekday is None:
        return tr('hijri_short', code, d=hd, m=month, y=hy)
    return tr('hijri_date', code, wd=WEEKDAYS[code][weekday], d=hd, m=month, y=hy)


def greg_date(d, code=None):
    code = code or lang()
    return tr('greg_date', code, d=d.day, m=GREG_MONTHS[code][d.month - 1], y=d.year)


def weekday(i, code=None):
    return WEEKDAYS[code or lang()][i]


def picker_labels():
    """"العربية — Arabic" style labels, readable whatever font the skin has."""
    return ['%s — %s' % (NATIVE[c], ENGLISH_NAME[c]) if c != 'en' else 'English' for c in LANGS]
