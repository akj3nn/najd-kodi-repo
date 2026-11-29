# أدوات تطوير «إحصائيات نجد»
لا تدخل في المستودع الذي يقرأه كودي (build_repo.py يقرأ src/ فقط).

- `make_xml.py <out.xml>` يولّد `resources/skins/Default/1080i/najd-stats.xml` (عدّل التصميم هنا لا في الملف الناتج).
- `make_art.py <addon_dir>` يولّد الأيقونة والخلفية والشارات والرموز.
- `harness.py <addon_dir> <out_dir>` يشغّل الإضافة على كودي وهمي ومكتبة تجريبية ويكتب state.json.
- `render.py <addon_dir> state.json <tab> <focus_id> out.jpg` معاينة تقريبية للنافذة.

مثال من جذر المستودع:
    A=src/script.najd.stats; T=tools/najd-stats
    python3 $T/make_xml.py $A/resources/skins/Default/1080i/najd-stats.xml
    python3 $T/harness.py $A /tmp && python3 $T/render.py $A /tmp/state.json overview 9101 /tmp/o.jpg
