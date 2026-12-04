# -*- coding: utf-8 -*-
import importlib.util as _u, os as _o
_s=_u.spec_from_file_location('c1',_o.path.join(_o.path.dirname(__file__),'lessons_1.py'));_m=_u.module_from_spec(_s);_s.loader.exec_module(_m)
mk=_m.mk; q=_m.q
KIT = r'''/* TA3ALAM design system + dashboard: كل حاجة بمتغيرات وتجاوب ووضع داكن */
:root {
  --bg: #f5f6fb; --surface: #ffffff; --text: #1b1b2f; --muted: #6b7090;
  --accent: #5148c8; --accent-2: #176b91; --ok: #1f9d63; --warn: #d98a00; --bad: #d63a4a;
  --radius: 16px; --shadow: 0 6px 20px rgba(30, 30, 80, .08); --gap: 16px;
}
@media (prefers-color-scheme: dark) {
  :root { --bg: #0f1226; --surface: #1a1e3a; --text: #eef0ff; --muted: #a9aed6; --shadow: 0 6px 20px rgba(0,0,0,.35); }
}
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--text); font-family: system-ui, Tahoma, sans-serif; line-height: 1.7; }

.app { display: grid; grid-template-columns: 1fr; min-height: 100vh; }
.sidebar { background: linear-gradient(160deg, var(--accent), var(--accent-2)); color: #fff; padding: 20px; }
.sidebar a { display: block; color: inherit; text-decoration: none; padding: 10px 12px; border-radius: 12px; transition: background .2s; }
.sidebar a:hover, .sidebar a[aria-current="page"] { background: rgba(255,255,255,.18); }
.content { padding: 20px; }

.topbar { display: flex; align-items: center; justify-content: space-between; gap: var(--gap); flex-wrap: wrap; margin-bottom: 20px; }
.topbar h1 { font-size: clamp(1.4rem, 4vw, 2rem); margin: 0; }

.stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: var(--gap); }
.card { background: var(--surface); border-radius: var(--radius); padding: 18px; box-shadow: var(--shadow); animation: rise .4s ease both; }
.card:nth-child(2) { animation-delay: .06s; }
.card:nth-child(3) { animation-delay: .12s; }
.card .value { font-size: 2rem; font-weight: 700; }
.card .label { color: var(--muted); }

.badge { display: inline-block; padding: 2px 12px; border-radius: 999px; font-size: .85rem; color: #fff; }
.badge.ok { background: var(--ok); } .badge.warn { background: var(--warn); } .badge.bad { background: var(--bad); }

.table-wrap { margin-top: 24px; overflow-x: auto; }
table { width: 100%; border-collapse: collapse; background: var(--surface); border-radius: var(--radius); overflow: hidden; box-shadow: var(--shadow); }
th, td { padding: 12px 14px; text-align: right; border-bottom: 1px solid rgba(127,127,160,.2); }
tbody tr:hover { background: rgba(127,127,160,.1); }

.btn { background: var(--accent); color: #fff; border: 0; padding: 10px 22px; border-radius: 999px; cursor: pointer; font: inherit; transition: transform .2s ease, box-shadow .2s ease; }
.btn:hover { transform: translateY(-2px); box-shadow: 0 8px 20px rgba(81, 72, 200, .35); }
.btn:focus-visible { outline: 3px solid var(--accent-2); outline-offset: 3px; }

@keyframes rise { from { opacity: 0; transform: translateY(12px); } to { opacity: 1; transform: none; } }

@media (min-width: 900px) {
  .app { grid-template-columns: 240px 1fr; }
  .sidebar { position: sticky; top: 0; height: 100vh; }
  .content { padding: 32px; }
}
@media (prefers-reduced-motion: reduce) {
  * { animation: none !important; transition: none !important; }
}'''
L={}
L['css_l8']=mk('المشروع النهائي: نظام تصميم ولوحة تحكم متجاوبة احترافية',
 "ده مشروعك النهائي في CSS: نظام تصميم (Design System) كامل ولوحة تحكم Dashboard بمستوى محترف: ثيم بمتغيرات، وضع داكن تلقائي، Grid وFlex، كروت إحصائيات متحركة، جدول متجاوب، أزرار بحالات، وإتاحة وصول.",
 "المشروع مبني على متغيرات في :root تتحكم في كل الألوان والمسافات والظلال، تخطيط Grid بسايدبار ثابت على الشاشات الكبيرة وعمود واحد على الموبايل، كروت إحصائيات بشبكة auto-fit، جدول بتمرير أفقي على الضيق، حركة دخول خفيفة، focus-visible واضح للكيبورد، واحترام prefers-reduced-motion.",
 [("Design System","مجموعة قواعد وألوان ومكونات موحدة."),("focus-visible","إطار واضح للتنقل بالكيبورد."),("Dashboard","لوحة تعرض مؤشرات وبيانات.")],
 ["انسخ النظام في ملف style.css.","اربطه بصفحة HTML فيها sidebar وcards وtable.","غيّر المتغيرات لهويتك.","جرّب الوضع الداكن وتغيير حجم الشاشة."],
 [("نظام التصميم واللوحة",KIT)],
 {"نظام التصميم واللوحة":"لوحة تحكم: سايدبار بتدرج لوني (يظهر فوق المحتوى على الموبايل وعلى الجنب من 900px)، كروت إحصائيات بحركة دخول، شارات حالة ملونة، جدول بتمرير أفقي، أزرار بحركة hover، ووضع داكن تلقائي. (تم التحقق من توازن الأقواس؛ العرض الفعلي في المعاينة.)"},
 [("ألوان ومسافات مكتوبة في كل مكان","استخدم المتغيرات."),("نسيان focus-visible","مستخدم الكيبورد لازم يشوف أنا فين.")],
 "ضيف بادج جديد .badge.info بلون --accent-2 وكارت إحصائية رابع بتأخير حركة .18s.",
 KIT,
 KIT+"\n.badge.info { background: var(--accent-2); }\n.card:nth-child(4) { animation-delay: .18s; }",
 [q("إيه أفضل مكان لتعريف الألوان؟",["متغيرات في :root","كل قاعدة لوحدها","في HTML","JavaScript فقط"],0,"متغيرات."),q("الوضع الداكن التلقائي بيعتمد على؟",["prefers-color-scheme","hover","focus","media print"],0,"تفضيل النظام."),q("ليه focus-visible؟",["لتوضيح موضع الكيبورد","للزينة","للسرعة","للحركة"],0,"وصول."),q("الجدول الواسع على الموبايل؟",["overflow-x: auto","يتخفى","يتصغر لصفر","float"],0,"تمرير أفقي.")],
 ["نظام تصميم = متغيرات + مكونات.","التجاوب والوضع الداكن والوصول جزء من الجودة.","التفاصيل الصغيرة هي اللي بتفرق."],
 "اربط الـCSS بصفحة HTML من مشروعك السابق وانشرها.",
 ["تبني نظام تصميم.","تعمل لوحة متجاوبة.","تراعي الوصول والحركة."], minutes=60)
