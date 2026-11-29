# دراسة بنية Arctic Fuse قبل البرمجة — تقرير المرحلة الأولى

هذا التقرير مبني على قراءة الملفات الفعلية للسكنات والإضافات (لا على الافتراض):

| المكوّن | النسخة المدروسة | يتطلب |
|---|---|---|
| `skin.arctic.fuse` (AF1) | 0.7.39~omega | xbmc.gui 5.17 (Kodi 21) |
| `skin.arctic.fuse.2` (AF2) | 2.12.12 | xbmc.gui 5.17 (Kodi 21 Omega) |
| `skin.arctic.fuse.3` (AF3) | 3.5.12 | xbmc.gui 5.18 (Kodi 22 Piers) |
| `script.skinvariables` | 2.3.15 | محرك القوائم والودجات في السكنات الثلاثة |

> لا يوجد كودي مثبّت في بيئة التطوير، لذلك تُفحص النسخة الفعلية لكودي والسكن **وقت التشغيل** من داخل الإضافة
> (`System.BuildVersion` و`xbmc.getSkinDir()` و`Addons.GetAddonDetails`)، وكل ميزة تتحقق من دعم السكن لها قبل أن تظهر.

## 1. كيف تُبنى الشاشة الرئيسية في Arctic Fuse

السكنات الثلاثة **لا تستخدم** `script.skinshortcuts` القديم. القوائم والودجات تديرها `script.skinvariables` بهذه الدورة:

1. **القيم الافتراضية** داخل السكن: `special://skin/shortcuts/skinvariables-shortcut-<menu>.json`.
2. **تخصيصات المستخدم**: `special://profile/addon_data/script.skinvariables/nodes/<skin>/skinvariables-shortcut-<menu>.json`
   حيث `<skin>` = معرّف السكن، أو `معرّف-المستخدم` إذا كان «مستخدم السكن» (`Skin.String(SkinVariables.SkinUser)`) مفعّلاً.
   إذا لم يوجد ملف المستخدم تنسخ skinvariables الملف الافتراضي إليه عند أول تعديل.
3. **التوليد**: `RunScript(script.skinvariables,action=buildtemplate)` يقرأ `shortcuts/skinvariables-generator.json`
   ويكتب ملف XML داخل مجلد السكن نفسه: `1080i/script-skinvariables-generator-includes-<user>.xml`
   (وفي النسخ الحديثة ملف لكل ملف تعريف كودي `...-kodiprofile-<md5>.xml` مع ملف «موزّع» بالاسم الأصلي).
4. `Includes.xml` يضمّن هذا الملف. **هذا الملف لا يأتي مع السكن**؛ إذا لم يُولَّد أو تلف تظهر الرئيسية فارغة أو بلا قوائم.
5. بعد التوليد تستدعي skinvariables `ReloadSkin()` (إعادة تحميل السكن فقط، وليست إعادة تشغيل كودي).

### بنية عنصر القائمة (موحّدة في AF1/2/3)
```json
{"label": "...", "icon": "...", "path": "...", "target": "videos",
 "guid": "guid-xxxxxxxx", "submenu": [...], "widgets": [...],
 "widget_style": "Poster", "widget_limit": "20", "disabled": "True"}
```
- AF1/AF2: القائمة الرئيسية `homemenu` (عناصرها تحمل `submenu` و`widgets`) + `sidemenu` + `searchmenu` + `powermainmenu`.
- AF3: القائمة الرئيسية هي `hubs` (كل Hub نافذة 1101…1109 وله `disabled`)، وقوائمه في ملفات منفصلة
  `<window>submenu` و`<window>widgets`، إضافة إلى `homewidgets` و`homesubmenu` و`searchwidgets` و`powermenu`.
- `skinvariables-shortcut-config.json` و`-context.json` ملفات إعداد (قاموس) وليست قوائم — لا تُعدَّل.

### خصائص الودجت المدعومة (تم التحقق من قوالب المولّد)
- `widget_style`: القيم تختلف بين النسخ (AF3: Poster, Landscape, Square, Card, Ranked, Shelf…؛ AF2: Poster, Landscape, Banner, Apps…).
  **الإضافة تستخرج القيم المسموحة من ملفات المولّد في السكن المثبّت** ولا تستخدم قائمة ثابتة.
- `widget_limit`: مدعوم فقط حيث يظهر `{item_widget_limit}` في قوالب المولّد (AF3 مؤكد).
- `disabled`: مدعوم حيث يظهر `{item_disabled}!=True` (AF2/AF3 للودجات والـHubs).

### ذاكرة skinvariables المؤقتة — قيد مهم
skinvariables تحتفظ بنسخة من كل قائمة في خاصية `Window(10000).SkinVariables.ShortcutsNode.<skin>-<file>`.
إذا كتبنا الملف ولم نمسح هذه الخاصية فإن محرّر السكن قد **يكتب النسخة القديمة فوق تعديلنا**.
لذلك: بعد كل كتابة نمسح الخاصية ونحدّث `SkinVariables.ShortcutsNode.Reload`، ثم نعيد التوليد بالقوة
`buildtemplate,force` لأن بصمة التغيير (hash) في skinvariables لا تشمل ملفات القوائم.

## 2. إعدادات السكن
- تُخزَّن في `special://profile/addon_data/<skin>/settings.xml` ويكتبها كودي بنفسه.
  **تعديل هذا الملف أثناء التشغيل غير آمن** (كودي يكتب فوقه). الطريقة الصحيحة: `Skin.SetBool / Skin.Reset / Skin.SetString`
  وهي تعمل على السكن الحالي فقط.
- أسماء الإعدادات تختلف بين النسخ (مثال: `Background.DisableVideo` موجود في الثلاث؛ `Trailers.EnableAutoPlayback` في AF1/AF2 فقط؛
  `Spotlight.EnableSlide` في AF3 فقط). لذلك **كل إعداد جاهز يُفحص وجوده في ملفات XML للسكن المثبّت قبل عرضه أو تطبيقه**.
- إعدادات كودي العامة (مثل `lookandfeel.skinzoom` لتكبير الواجهة) تُعدَّل عبر JSON-RPC `Settings.SetSettingValue` وهي قابلة للتراجع.

## 3. علاقة السكن بالإضافات
- الاعتماديات في `addon.xml` للسكن: skinvariables، texturemaker، TMDb Helper، حزم الصور والخطوط. تعطّل أي منها
  (خصوصاً skinvariables) يكسر الرئيسية. تُفحص بـ `Addons.GetAddonDetails` مع مقارنة الإصدار المطلوب.
- الودجات مسارات: `plugin://<addon>/...` أو `special://skin/extras/playlists/*.xsp` أو `library://` أو `videodb://` أو `pvr://`.
  مسارات TMDb Helper تحتوي `$INFO[Window(Home).Property(TMDbHelper.Widgets.Reload)]` لإعادة التحميل.

## 4. ما يمكن تنفيذه فعلياً (مؤكد)
| الوظيفة | الطريقة | الأمان |
|---|---|---|
| قراءة/تعديل القوائم والودجات | ملفات JSON للمستخدم + مسح الذاكرة + `buildtemplate,force` | آمن مع نسخة احتياطية |
| إعادة توليد الرئيسية | `RunScript(script.skinvariables,action=buildtemplate,force)` | آمن |
| اختبار ودجت | JSON-RPC `Files.GetDirectory` في خيط منفصل مع مهلة | قراءة فقط |
| تفعيل إضافة معطلة | `Addons.SetAddonEnabled` | قابل للتراجع |
| تثبيت إضافة ناقصة | `InstallAddon(id)` (كودي يطلب الموافقة) | بموافقة المستخدم |
| إعدادات السكن | `Skin.SetBool/Reset` بعد التحقق من وجود الإعداد | قابل للتراجع (تُحفظ القيم السابقة) |
| تكبير الواجهة | `lookandfeel.skinzoom` | قابل للتراجع |
| فحص XML | تحليل ملفات `1080i` وملفات القوائم و`advancedsettings.xml` | قراءة فقط |
| تحليل السجل | قراءة آخر جزء من `special://logpath/kodi.log` | قراءة فقط |

## 5. القيود
- لا يمكن معاينة شكل الرئيسية الفعلي قبل التوليد؛ المعاينة المتاحة: **قائمة مقارنة قبل/بعد** للتغييرات قبل تطبيقها.
- ملف المولّد داخل مجلد السكن: تحديث السكن يحذفه، فيلزم إعادة التوليد (الإضافة تكتشف ذلك وتصلحه).
- لا تُعدَّل ملفات السكن الأصلية إطلاقاً؛ كل التعديلات في ملفات المستخدم فقط.
- غياب العناصر في ودجت ليس عطلاً بالضرورة (قائمة «قيد المشاهدة» فارغة طبيعياً) — يُصنَّف «فارغ» لا «معطل».
- مسارات فيها `$VAR[...]` تعتمد على السكن ولا يمكن حلها من بايثون؛ تُعلَّم «ديناميكية» ولا تُختبر.
- الإضافات (plugin) قد تستغرق وقتاً أو تطلب تسجيل دخول؛ الاختبار بمهلة، وتجاوز المهلة يُعرض «بطيء» لا «معطل».
- لا يُعاد تشغيل كودي أبداً من الإضافة؛ أقصى ما تفعله `ReloadSkin()` وبعد موافقة المستخدم.

## 6. التخصيص الكامل للمظهر (أُضيف في 1.1.0)
- **قائمة إعدادات السكن:** AF3 يعرّف كل إعداداته في `shortcuts/skinvariables-skinsettings.json` (فئات، مجموعات، أوامر،
  شروط). AF1/AF2 تعرّفها في ملفات XML باسم `*SkinSettings*`. الإضافة تقرأ الاثنين. الأوامر المشروطة تُقيَّم كلها
  قبل التنفيذ (كما يفعل كودي)، والإعدادات التي تعتمد شروطها على متغيرات لا يحلها إلا السكن (`$EXP`/`$VAR`) لا تُعرض.
- **الألوان:** تُخزَّن كنصوص سكن مثل `focuscolor.name` و`gradientcolor.name` بقيمة ARGB. تُكتشف من أوامر
  `Skin.SetString(<اسم>color...,<8 خانات>)` في السكن، ومعها لوحة ألوان السكن نفسها.
- **ثيمات الألوان:** `Action_Scheme_Onclick_<الاسم>` في AF. يُنفَّذ الفرع الافتراضي فقط، وتُترك أوامر فيها متغيرات سكن.
- **الخلفية:** `Skin.String(Background.Image)` مع الصور في `extras/backgrounds`.
- **ثيمات كودي:** `lookandfeel.skincolors` (ملفات `colors/`) و`lookandfeel.font` (fontsets في `Font.xml`)
  و`lookandfeel.skintheme` (ملفات `.xbt`). تغييرها يجعل كودي يعيد تحميل السكن.
- **قسم جديد في AF3:** الأقسام خانات ثابتة (1101…1109)؛ القسم الجديد = تفعيل خانة مخفية مع اسم وأيقونة وودجات.
- **القيد:** بعض ألوان AF مرسومة داخل الصور أو مولّدة بإضافة texturemaker، فلا يمكن تغييرها من خارج السكن.

## 7. الأقسام والثيمات الجاهزة (أُضيف في 1.2.0)
- مصدر المحتوى: `plugin.video.themoviedb.helper` (اعتمادية في كل نسخ Arctic Fuse). قائمة `info=discover` تمرّر
  معاملات TMDb كما هي (`with_original_language` و`with_origin_country`)، و`with_genres` يُمرَّر كأرقام مع `with_id=True`،
  وعند أكثر من نوع يلزم `with_separator=OR` وإلا يُؤخذ الأول فقط — تحققت من ذلك في `lists_discover.py`.
- التواريخ النسبية (`first_air_date.lte=t-0`) يفهمها TMDb Helper ليعرض «الأحدث» حتى اليوم.
- AF3: الأقسام خانات ثابتة (8 خانات). الثيم يعيد ترتيب الخانات ويخفي الزائد؛ الإضافة تستخدم الخانات المخفية فقط،
  وإن لم تكفِ تُعرض «صفوف في الرئيسية» بديلاً. AF1/AF2: الأقسام عناصر في `homemenu` بلا حد.
- القيد: الأقسام المعتمدة على الإنترنت تحتاج TMDb Helper مفعّلة؛ «مكتبتي فقط» لا تحتاجها.

## 8. المعاينة المباشرة «صمم ثيمك» (أُضيف في 1.3.0)
- ألوان Arctic Fuse تُقرأ عبر متغيرات (`$VAR` → `$INFO[Skin.String(focuscolor.name)]`)، والخلفيات عبر
  `$INFO[Skin.String(Background.Image)]`، وكودي يعيد تقييمها باستمرار. لذلك يظهر تغييرها فوراً على الرئيسية دون إعادة
  تحميل — وهي الطريقة نفسها التي يعاين بها معالج إعداد السكن الألوان.
- مع لون التمييز يضبط السكن `RevertSelectedText` (نص داكن على تمييز ملوّن)؛ الإضافة تفعل المثل.
- نافذة الإضافة حوار (WindowXMLDialog) يرسم لوحته فقط (0–720)، فيبقى الجزء الأيمن يعرض الرئيسية الحقيقية تحتها.
- ما يحتاج إعادة توليد أو تحميل (نمط الودجات، `lookandfeel.skinzoom`، ثيمات الألوان والخطوط في كودي) لا يمكن معاينته
  حياً، فيُجمع ويُطبَّق عند «تطبيق».
- الإلغاء يرجع كل إعداد لمسته الجلسة إلى قيمته عند الفتح (منطقية ونصية).
