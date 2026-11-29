# أدوات تطوير «مساعد سكن نجد»
لا تدخل في المستودع الذي يقرأه كودي (build_repo.py يقرأ src/ فقط).

- `make_art.py <addon_dir>` يولّد الأيقونة والخلفية ورموز الأقسام.
- `preview.py <skin_dir> <skin_id> <section> <out.png> [100|200]` يشغّل المتحكم الحقيقي على مجلد سكن
  (مع كودي وهمي) ويرسم معاينة تقريبية للنافذة.

مثال من جذر المستودع (بعد `git clone https://github.com/jurialmunkey/skin.arctic.fuse.3 /tmp/af3`):

    python3 tools/najd-skinassistant/preview.py /tmp/af3 skin.arctic.fuse.3 widgets /tmp/w.png
- `gallery.py <skin.arctic.fuse.3> <out_dir>` يجهّز حالة واقعية (فحص، ودجات مختبرة، نسخ، مظهر محفوظ)
  ويرسم كل شاشات الإضافة (18 صورة) — هكذا وُلّدت الصور في `screenshots/`.
