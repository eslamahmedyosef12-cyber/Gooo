# دورة X-3 — مراجعة استخدام التطبيقات (الدفعة الأولى)

- **التاريخ:** ٢٩ ديسمبر ٢٠٢٦، ١٢:٣٠–١٢:٤٥ ص
- **الطريقة:** تحميل الـAPK المنشور فعلًا، فكه بـandroguard 4.1.4 (package/version/minSdk/targetSdk/الصلاحيات/الأنشطة/نصوص dex)، واستخراج كل الـURLs، وبعدها طلب HTTP حقيقي لكل endpoint.
- **مفيش تجربة على جهاز.** اللي مكتوب هو اللي اتحقق من الكود والسيرفر بس.

## ١) تويست — TwistGoo 4.76 (com.elmasrygoo.twist، minSdk 21، targetSdk 30) — **خطر عالي**

| العيب | الدليل | السبب المحتمل | الإصلاح |
| --- | --- | --- | --- |
| فيد التحديث الداخلي بيعلن نسخة **أقدم** من المثبت | `https://twist-bot.vercel.app/update.json` → 200 وبيقول `versionName=4.70`, `versionCode=101`، والمثبت 4.76 (107) | الفيد مش بيتحدّث مع كل إصدار | توليد الفيد من نفس مصدر الكارت (`goo-hub.surge.sh/apk/twist/version.json` = 4.76 ✓) |
| لينك الـAPK جوه نفس الفيد **ميت** | `https://twist-bot.vercel.app/TwistGoo.apk` → **HTTP 501** | الفيد بيشاور على ملف مش موجود | تحويله لـ`goo-hub.surge.sh/apk/twist/TwistGoo-4.76.apk` |
| مصدر البروكسي **بيعلّق** | `https://twist-bot.vercel.app/proxies.json` → **timeout بعد ٢٠ ثانية (000)** | السيرفر مش بيرد | شيل الاعتماد عليه أو حط timeout + fallback |
| لينكات placeholder في الـbuild | `https://example.com/twistgoo-update.json` → 404، `https://example.com/eg-proxies.txt` → 404 | نسيان استبدال placeholders | شيلهم أو استبدلهم |
| اعتماد على قوائم بروكسي مجانية | proxyscrape → 200 بس **54 بايت (فاضية)**؛ geonode → 200؛ proxifly → 200 | ثبات وأمان | مصدر واحد متحكم فيه |

سليم: `api.twistmena.com/music/` → 403 (توثيق، متوقع)، `etisalat-bot.twistgoo7k3.workers.dev/twist/queue` → 401 (مفتاح، متوقع)، كارت الهاپ وفيده متطابقين.

## ٢) رفقة القرآن — 1.5.0 (com.goo.rifqa) — **خطر حرج**

- التطبيق كله WebView على `https://rifqa-quran.surge.sh/`.
- اللينك بيرد 200 لكن محتواه صفحة **«الموقع متوقف مؤقتًا»** (٨٤٥ بايت) → التطبيق بيفتح على صفحة إغلاق ومفيش أي محتوى.
- ده مطابق لإغلاق يوسف للموقع ١٨ ديسمبر. **الإصلاح:** لينك جديد، أو نقل المحتوى جوه التطبيق.

## ٣) GOO Hub — 2.4.1 (com.goo.hub) — خطر متوسط (موروث)

- `assets/app.js` جوه الـAPK **مطابق بالبصمة** للـ`app.js` اللايف (`6d5d50a2…`) → الكتالوج بيتحمّل من `projects.json` اللايف، فعيوب الكتالوج (حقل `updated` القديم، كارت rifqa) بتظهر جوه التطبيق برضه.

## ٤) المكتبة — 1.1.24 (com.goo.library) — سليم

- `goo-library.surge.sh/app/catalog.json` → 200 (49KB، 19 مادة / 196 ملف / 114 فيديو / 2352 صفحة).
- `app/version.json` → 200، بيشاور على نفس APK الكارت ونفس البصمة.

## ٥) شبكة GOO — 5.4.0 (com.goo.net) — سليم في اللي اتفحص

- فيد `goo-hub.surge.sh/apk/goonet/version.json` → 200.
- `api-my.te.eg` → 200، endpoints اختبار السرعة (cloudflare/proof.ovh) موجودة.
- `ACCESS_FINE_LOCATION` معلنة — مش عيب مؤكد، محتاجة تتأكد إنها لمسح الشبكات على أندرويد ١١.

## ٦) مباريات النهاردة — 1.2.0 — سليم

- WebView على `https://goo-matches.surge.sh/` → 200، صفحة حقيقية RTL.

## ٧) كيبورد GOO — 14.0 — سليم

- التحديث من `api.github.com/.../releases/tags/` (API عام، حد ٦٠ طلب/ساعة بدون توثيق).
- targetSdk 34، minSdk 24.

## محتاج تجربة يد على موبايل

- كل سلوك الـWebView (رفقة، مباريات، المكتبة)، وأي كراش وقت التشغيل، وشكل الواجهات على Realme C21.

## لسه ما اتفحصش

سكينة، منهجي، مذاكرة (study)، مذاكرة ذكية، حل الرياضيات، تنزيل، برمجة بايثون، Beam، PZero، تسريع الألعاب، booster، أدوات ذكية، التقرير اليومي، HEIST، الخزنة، الملاحظات، المحفظة، الاستوديو، DEEN، المشغل، الماسح، BRAIN، محرر الأكواد، اللانشر، كارت كوريو، توفاس، اتصالات، الفهرس، CYBER SCANNER، تويست Goo، تعلّم — الدفعة الجاية.
