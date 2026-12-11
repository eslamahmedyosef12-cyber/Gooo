# -*- coding: utf-8 -*-
import importlib.util as _u, os as _o
_s=_u.spec_from_file_location('l1',_o.path.join(_o.path.dirname(__file__),'lessons_1.py'));_m=_u.module_from_spec(_s);_s.loader.exec_module(_m)
mk=_m.mk
SITE = r'''<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="موقع شخصي احترافي لمطوّر ويب: نبذة ومشاريع ومهارات وتواصل">
  <meta property="og:title" content="سارة | مطورة ويب">
  <meta property="og:description" content="مشاريع حقيقية ومهارات وطريقة تواصل">
  <title>سارة | مطورة ويب</title>
  <style>
    :root { --bg:#0f1226; --card:#1a1e3a; --text:#eef0ff; --muted:#a9aed6; --accent:#7c6cff; }
    * { box-sizing: border-box; }
    body { margin:0; font-family: system-ui, "Segoe UI", Tahoma, sans-serif; background:var(--bg); color:var(--text); line-height:1.8; }
    a { color: var(--accent); }
    .skip { position:absolute; top:-40px; right:8px; background:var(--accent); color:#fff; padding:8px 12px; border-radius:8px; }
    .skip:focus { top:8px; }
    header { position:sticky; top:0; background:rgba(15,18,38,.92); display:flex; justify-content:space-between; align-items:center; padding:12px 20px; }
    nav a { margin-inline-start:16px; text-decoration:none; }
    .hero { text-align:center; padding:72px 20px; }
    .hero h1 { font-size: clamp(2rem, 6vw, 3.4rem); margin:0; }
    .btn { display:inline-block; background:var(--accent); color:#fff; padding:10px 22px; border-radius:999px; text-decoration:none; border:0; font-size:1rem; cursor:pointer; }
    section { max-width:960px; margin:0 auto; padding:40px 20px; }
    .grid { display:grid; grid-template-columns:repeat(auto-fit, minmax(240px, 1fr)); gap:16px; }
    article { background:var(--card); border-radius:16px; padding:18px; }
    table { width:100%; border-collapse:collapse; }
    th, td { padding:10px; border-bottom:1px solid #2c3160; text-align:right; }
    form { display:grid; gap:10px; }
    input, textarea { padding:10px; border-radius:10px; border:1px solid #2c3160; background:var(--card); color:var(--text); font:inherit; }
    footer { text-align:center; color:var(--muted); padding:30px; }
  </style>
</head>
<body>
  <a class="skip" href="#main">تخطى للمحتوى</a>
  <header>
    <strong>سارة</strong>
    <nav aria-label="القائمة الرئيسية">
      <a href="#about">نبذة</a>
      <a href="#projects">مشاريع</a>
      <a href="#experience">خبرات</a>
      <a href="#contact">تواصل</a>
    </nav>
  </header>
  <main id="main">
    <div class="hero">
      <h1>أبني مواقع سريعة وجميلة</h1>
      <p>مطورة ويب بدرس تفاصيل التجربة قبل الكود.</p>
      <a class="btn" href="#contact">اشتغل معايا</a>
    </div>
    <section id="about">
      <h2>نبذة عني</h2>
      <p>بدأت أتعلم الويب من سنتين، وعملت 12 مشروع حقيقي لعملاء ومتطوعين. بحب الكود النضيف وسهولة الاستخدام.</p>
      <h3>مهاراتي</h3>
      <ul>
        <li>HTML دلالي وسهل الوصول</li>
        <li>CSS متجاوب</li>
        <li>JavaScript للتفاعل</li>
      </ul>
    </section>
    <section id="projects">
      <h2>مشاريعي</h2>
      <div class="grid">
        <article>
          <h3>متجر كتب</h3>
          <p>سلة مشتريات وكوبونات وبحث.</p>
          <a href="https://example.com/books" target="_blank" rel="noopener">شاهد المشروع</a>
        </article>
        <article>
          <h3>تطبيق مهام</h3>
          <p>قوائم وتذكيرات وتخزين محلي.</p>
          <a href="https://example.com/todo" target="_blank" rel="noopener">شاهد المشروع</a>
        </article>
        <article>
          <h3>مدونة تقنية</h3>
          <p>مقالات بالعربي مع بحث وتصنيفات.</p>
          <a href="https://example.com/blog" target="_blank" rel="noopener">شاهد المشروع</a>
        </article>
      </div>
    </section>
    <section id="experience">
      <h2>الخبرات</h2>
      <table>
        <caption>رحلتي المهنية</caption>
        <thead>
          <tr><th>السنة</th><th>الدور</th><th>أهم إنجاز</th></tr>
        </thead>
        <tbody>
          <tr><td>2025</td><td>مطورة مستقلة</td><td>9 مواقع لعملاء</td></tr>
          <tr><td>2026</td><td>متطوعة في مبادرة تعليمية</td><td>منصة دروس لـ 300 طالب</td></tr>
        </tbody>
      </table>
    </section>
    <section id="contact">
      <h2>تواصل معايا</h2>
      <form action="/contact" method="post">
        <label for="n">الاسم</label>
        <input id="n" name="name" type="text" required minlength="3" autocomplete="name">
        <label for="e">البريد الإلكتروني</label>
        <input id="e" name="email" type="email" required autocomplete="email">
        <label for="m">رسالتك</label>
        <textarea id="m" name="message" rows="4" required minlength="10"></textarea>
        <button class="btn" type="submit">إرسال</button>
      </form>
    </section>
  </main>
  <footer>
    <p>تم بناء الموقع بـ HTML و CSS فقط.</p>
  </footer>
</body>
</html>'''
L={}
L['html_l8']=mk('المشروع النهائي: موقع شخصي احترافي كامل',
 "ده مشروعك النهائي في HTML: موقع شخصي/معرض أعمال كامل بمستوى محترف، بيجمع كل اللي اتعلمته: هيكل دلالي، روابط، قوائم، جدول، نموذج، إتاحة وصول، وSEO، وتصميم متجاوب بـ CSS مدمج.",
 "الموقع مقسم لهيدر ثابت وقسم رئيسي (نبذة، مشاريع بكروت، خبرات في جدول، تواصل في نموذج) وفوتر. فيه رابط تخطي للمحتوى للوحة المفاتيح، وmeta للـSEO والمشاركة، وviewport، وتخطيط شبكي بيتظبط على أي شاشة، وحقول بتتحقق من الإدخال من غير JavaScript.",
 [("Responsive","تصميم بيتأقلم مع حجم الشاشة."),("Open Graph","وسوم بتحدد شكل مشاركة الرابط."),("Skip link","رابط يوفر التنقل للمستخدم بالكيبورد.")],
 ["انسخ الهيكل وغير بياناتك.","ضيف مشروعين حقيقيين ليك.","جرّبه على شاشة صغيرة وكبيرة.","راجع: كل صورة alt؟ كل حقل label؟"],
 [("موقع شخصي كامل",SITE)],
 {"موقع شخصي كامل":"موقع داكن بهيدر ثابت، قسم بطل بعنوان وزر، نبذة وقايمة مهارات، ثلاث كروت مشاريع في شبكة متجاوبة، جدول خبرات، نموذج تواصل بتحقق تلقائي، وفوتر. (تم التحقق من توازن الوسوم؛ العرض الفعلي يتم في المعاينة داخل المحرر.)"},
 [("ترك بيانات المثال","غيّر الاسم والمشاريع لبياناتك الحقيقية."),("إضافة وصف طويل لكل حاجة","الاحتراف في الوضوح والاختصار.")],
 "عدّل الموقع: غيّر الاسم والألوان، وضيف قسم 'شهادات' بقايمة، وكارت رابع لمشروع حقيقي.",
 SITE,
 SITE.replace("</div>\n    </section>\n    <section id=\"experience\">","        <article>\n          <h3>مشروعي الرابع</h3>\n          <p>وصف قصير لمشروع حقيقي.</p>\n        </article>\n      </div>\n    </section>\n    <section id=\"certs\">\n      <h2>شهادات</h2>\n      <ul>\n        <li>شهادة HTML من TA3ALAM</li>\n      </ul>\n    </section>\n    <section id=\"experience\">",1),
 [("الوسم المناسب لكارت مشروع مستقل؟",["article","br","hr","em"],0,"article."),("ليه نحط رابط تخطي؟",["للزينة","علشان مستخدم الكيبورد يوصل للمحتوى بسرعة","للسرعة","لا فايدة"],1,"إتاحة وصول."),("إيه اللي بيخلي التخطيط يتأقلم مع الشاشة؟",["viewport وgrid متجاوب","اللون","الخط","الصورة"],0,"viewport + minmax."),("الحقل اللي بنتحقق منه تلقائيًا؟",["required و type=email","id","class","name فقط"],0,"سمات HTML.")],
 ["موقع كامل = هيكل + دلالة + نماذج + وصول + SEO.","التصميم المتجاوب جزء من الجودة.","غيّر المحتوى لبياناتك الحقيقية."],
 "انشر موقعك على GitHub Pages وشاركه مع صحابك.",
 ["تبني موقع شخصي كامل.","تراعي الوصول والـSEO.","تجهز الموقع للنشر."], minutes=60)
