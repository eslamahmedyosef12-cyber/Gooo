# -*- coding: utf-8 -*-
L = {}

L['python_m7_l1'] = dict(
 minutes=30,
 objectives=["تستورد modules جاهزة.","تقسّم الكود لملفات (modules).","تفهم الهدف من البيئة الافتراضية."],
 intro="Python معاها مكتبة ضخمة جاهزة (standard library). بدل ما تكتب كل حاجة من الصفر، بتستورد اللي محتاجه.",
 concept="import math بتجيب الـ module كله، و from math import sqrt بتجيب حاجة واحدة. أي ملف .py تقدر تستورده في ملف تاني. البيئة الافتراضية (venv) بتعزل مكتبات كل مشروع عن التاني علشان ماتتعارضش، وبتتعمل على الكمبيوتر بالأمر python -m venv env.",
 terms=[("Module","ملف Python فيه كود قابل للاستيراد."),("Package","مجلد فيه modules."),("venv","بيئة معزولة لمكتبات المشروع.")],
 steps=["استورد الـ module.","استخدم دوالّه بـ module.function.","على الكمبيوتر اعمل venv لكل مشروع."],
 examples=[("استيراد math","import math\nprint(math.sqrt(144))\nprint(math.pi)\nfrom math import floor\nprint(floor(3.9))"),("random و datetime","import random\nfrom datetime import date\nrandom.seed(1)\nprint(random.randint(1, 10))\nprint(date(2026, 12, 4).strftime('%d/%m/%Y'))"),("collections.Counter","from collections import Counter\nc = Counter('mississippi')\nprint(c.most_common(2))")],
 mistakes=[("تسمية ملفك بنفس اسم module (random.py)","هيستورد ملفك بدل المكتبة. غيّر الاسم."),("تثبيت كل المكتبات على النظام","استخدم venv لكل مشروع.")],
 task="استخدم math علشان تحسب مساحة دايرة نصف قطرها 5 (اطبع بتقريب رقمين).",
 starter="import math\n",
 solution="import math\nr = 5\nprint(round(math.pi * r ** 2, 2))",
 quiz=[("إيه فايدة import؟",["تحذف","تستخدم كود جاهز","ترسم","تحفظ"],1,"بتجيب كود جاهز."),
       ("إيه فايدة venv؟",["تسريع","عزل مكتبات كل مشروع","حذف","تشفير"],1,"عزل المكتبات."),
       ("from math import sqrt بتجيب؟",["كل math","sqrt بس","مفيش","pi"],1,"الدالة المحددة فقط."),
       ("ليه ماتسمّيش ملفك random.py؟",["مفيش مشكلة","هيتعارض مع المكتبة","بيحذف","ممنوع"],1,"هتستورد ملفك بالغلط.")],
 summary=["import لاستخدام كود جاهز.","كل ملف .py هو module.","venv يعزل المشروع."],
 homework="استخدم 3 modules مختلفة من المكتبة القياسية في برنامج واحد."
)

L['python_m7_l2'] = dict(
 minutes=30,
 objectives=["تكتب اختبارات بـ assert و unittest.","تستخدم print/logging لتتبع المشاكل.","تتبع طريقة منظمة لتصحيح الأخطاء."],
 intro="الكود اللي مش متختبر هيكسر في أسوأ وقت. الاختبار بيطمنك وإنت بتعدّل.",
 concept="الاختبار هو كود بيشغّل كودك على قيم معروفة ويقارن بالنتيجة المتوقعة. unittest جاهزة في Python. في التصحيح: اعرف المشكلة، اعزل الجزء، اطبع القيم الوسيطة، غيّر حاجة واحدة وجرّب.",
 terms=[("Unit test","اختبار لدالة صغيرة."),("Debugging","تتبع الأخطاء وإصلاحها."),("Regression","رجوع خطأ قديم بعد تعديل.")],
 steps=["اكتب دالة صغيرة.","اكتب اختبارات للحالات العادية والحدية.","شغلها بعد كل تعديل."],
 examples=[("assert بسيط","def is_adult(age):\n    return age >= 18\n\nassert is_adult(18) is True\nassert is_adult(17) is False\nprint('تمام')"),("unittest","import unittest\n\ndef add(a, b):\n    return a + b\n\nclass T(unittest.TestCase):\n    def test_add(self):\n        self.assertEqual(add(2, 3), 5)\n    def test_neg(self):\n        self.assertEqual(add(-1, 1), 0)\n\nsuite = unittest.defaultTestLoader.loadTestsFromTestCase(T)\nresult = unittest.TextTestRunner(verbosity=0).run(suite)\nprint('نجح' if result.wasSuccessful() else 'فشل')"),("اكتشاف خطأ بالطباعة","def average(nums):\n    total = 0\n    for n in nums:\n        total += n\n        print('debug', n, total)\n    return total / len(nums)\n\nprint(average([2, 4, 6]))")],
 mistakes=[("اختبار الحالة السهلة بس","جرّب القوائم الفاضية والحدود."),("تغيير كذا حاجة مرة واحدة أثناء التصحيح","غيّر حاجة واحدة وشغّل.")],
 task="اكتب دالة max_of(a, b) وثلاث assert تغطي: a أكبر، b أكبر، متساويين.",
 starter="def max_of(a, b):\n    pass\n",
 solution="def max_of(a, b):\n    return a if a >= b else b\n\nassert max_of(3, 1) == 3\nassert max_of(1, 3) == 3\nassert max_of(2, 2) == 2\nprint('تمام')",
 quiz=[("إيه هو الـ unit test؟",["اختبار دالة صغيرة","اختبار الجهاز","اختبار النت","اختبار الشاشة"],0,"اختبار وحدة صغيرة."),
       ("إيه الحالات اللي نختبرها؟",["العادية بس","العادية والحدية","مفيش","عشوائي"],1,"الحدية بتكشف مشاكل."),
       ("assert بتفشل بـ؟",["SyntaxError","AssertionError","KeyError","NameError"],1,"AssertionError."),
       ("أحسن طريقة للتصحيح؟",["تغيير كل حاجة","عزل المشكلة وتغيير حاجة واحدة","مسح الكود","إعادة التشغيل"],1,"عزل وتغيير تدريجي.")],
 summary=["اكتب اختبارات للحالات العادية والحدية.","unittest و assert.","صحح خطوة خطوة."],
 homework="اكتب دالة تحسب التقدير من الدرجة مع 6 اختبارات."
)

L['python_m7_l3'] = dict(
 minutes=30,
 objectives=["تفهم شكل JSON وتحوله لـ dict.","تجهز طلب HTTP.","تتعامل مع بيانات API بأمان."],
 intro="معظم التطبيقات بتتكلم مع سيرفرات بترد بـ JSON. لازم تعرف تقرا الرد وتتعامل مع الأخطاء.",
 concept="json.loads بتحوّل نص JSON إلى dict/list، و json.dumps بتعمل العكس. الطلب بيتبعت بـ urllib أو بمكتبة requests، والرد فيه status code (200 يعني نجح) وبيانات. الأمان: ماتحطش مفاتيح سرية في الكود، وتحقق من وجود المفاتيح باستخدام get.",
 terms=[("API","واجهة بتكلم بيها سيرفر."),("Status code","رقم بيقول نجح الطلب ولا لأ."),("JSON","صيغة تبادل بيانات نصية.")],
 steps=["احصل على نص JSON.","json.loads لتحويله.","استخدم get للقراءة الآمنة."],
 examples=[("قراءة JSON","import json\ntext = '{\"user\": \"ali\", \"repos\": [{\"name\": \"a\", \"stars\": 5}, {\"name\": \"b\", \"stars\": 12}]}'\ndata = json.loads(text)\nprint(data['user'])\nprint(max(r['stars'] for r in data['repos']))"),("تحويل لـ JSON","import json\nitem = {'name': 'كتاب', 'price': 50}\nprint(json.dumps(item, ensure_ascii=False))"),("تجهيز طلب بدون إرساله","from urllib.request import Request\nreq = Request('https://api.example.com/items', headers={'Accept': 'application/json'})\nprint(req.get_method(), req.full_url)")],
 mistakes=[("قراءة مفتاح مش موجود في رد API","استخدم data.get('key') أو try/except."),("وضع API key في الكود المنشور","خزّنه في متغير بيئة.")],
 task="عندك نص JSON فيه قائمة منتجات. احسب مجموع الأسعار.",
 starter="import json\ntext = '[{\"name\": \"a\", \"price\": 10}, {\"name\": \"b\", \"price\": 25}]'\n",
 solution="import json\ntext = '[{\"name\": \"a\", \"price\": 10}, {\"name\": \"b\", \"price\": 25}]'\nitems = json.loads(text)\nprint(sum(i['price'] for i in items))",
 quiz=[("json.loads بتعمل؟",["تحفظ ملف","تحوّل نص JSON لبيانات","ترسل طلب","تحذف"],1,"من نص إلى dict/list."),
       ("status 200 معناه؟",["فشل","نجح الطلب","غير موجود","ممنوع"],1,"200 نجاح."),
       ("إزاي نخزن API key بأمان؟",["في الكود","في متغير بيئة","في تعليق","على النت"],1,"متغير بيئة."),
       ("ليه نستخدم get؟",["أسرع","بيمنع KeyError","بيشفر","بيحفظ"],1,"قراءة آمنة.")],
 summary=["JSON ↔ dict بـ loads/dumps.","status code بيوضح النتيجة.","أسرار الـ API ماتتحطش في الكود."],
 homework="اكتب JSON لبيانات 3 طلاب وبرنامج يحسب متوسط درجاتهم."
)

L['python_m7_l4'] = dict(
 minutes=60,
 objectives=["تبني مشروع نهائي كامل: نظام مكتبة بقاعدة بيانات SQLite.","تدمج classes و SQL و أخطاء و اختبارات و تقارير.","تكتب كود منظم ممكن تعرضه في الـ portfolio."],
 intro="ده مشروعك النهائي في Python: نظام مكتبة حقيقي. بيسجل كتب وأعضاء، بيعمل استعارة وإرجاع مع قواعد (حد أقصى للاستعارة)، وبيطلّع تقرير. كل ده في قاعدة بيانات SQLite داخل الذاكرة، وبـ اختبارات بتثبت إنه شغال.",
 concept="المشروع بيتقسم لطبقات: (1) قاعدة البيانات والجداول، (2) class Library فيه المنطق، (3) أخطاء مخصصة، (4) اختبارات، (5) تقرير. الفصل ده بيخلي أي جزء يتغيّر من غير ما يكسر الباقي. تقدر بعد كده تضيف واجهة ويب أو تطبيق فوقه.",
 terms=[("SQLite","قاعدة بيانات خفيفة جاهزة مع Python."),("Custom Exception","خطأ مخصص للمشروع."),("Layered design","تقسيم الكود لطبقات.")],
 steps=["صمم الجداول: books و members و loans.","اكتب class Library بالدوال: add_book و add_member و borrow و return_book.","اكتب أخطاء مخصصة للقواعد.","اكتب الاختبارات ثم التقرير."],
 examples=[("نظام المكتبة الكامل","import sqlite3\n\nclass LibraryError(Exception):\n    pass\n\nclass Library:\n    MAX_LOANS = 2\n\n    def __init__(self):\n        self.db = sqlite3.connect(':memory:')\n        self.db.executescript('''\n            CREATE TABLE books(id INTEGER PRIMARY KEY, title TEXT, copies INTEGER);\n            CREATE TABLE members(id INTEGER PRIMARY KEY, name TEXT);\n            CREATE TABLE loans(book_id INTEGER, member_id INTEGER, returned INTEGER DEFAULT 0);\n        ''')\n\n    def add_book(self, title, copies=1):\n        cur = self.db.execute('INSERT INTO books(title, copies) VALUES (?, ?)', (title, copies))\n        return cur.lastrowid\n\n    def add_member(self, name):\n        cur = self.db.execute('INSERT INTO members(name) VALUES (?)', (name,))\n        return cur.lastrowid\n\n    def active_loans(self, member_id):\n        return self.db.execute('SELECT COUNT(*) FROM loans WHERE member_id=? AND returned=0', (member_id,)).fetchone()[0]\n\n    def borrow(self, book_id, member_id):\n        row = self.db.execute('SELECT copies FROM books WHERE id=?', (book_id,)).fetchone()\n        if row is None:\n            raise LibraryError('الكتاب غير موجود')\n        if row[0] <= 0:\n            raise LibraryError('لا توجد نسخ متاحة')\n        if self.active_loans(member_id) >= self.MAX_LOANS:\n            raise LibraryError('وصلت للحد الأقصى للاستعارة')\n        self.db.execute('UPDATE books SET copies = copies - 1 WHERE id=?', (book_id,))\n        self.db.execute('INSERT INTO loans(book_id, member_id) VALUES (?, ?)', (book_id, member_id))\n\n    def return_book(self, book_id, member_id):\n        cur = self.db.execute('UPDATE loans SET returned=1 WHERE book_id=? AND member_id=? AND returned=0', (book_id, member_id))\n        if cur.rowcount == 0:\n            raise LibraryError('لا توجد استعارة نشطة')\n        self.db.execute('UPDATE books SET copies = copies + 1 WHERE id=?', (book_id,))\n\n    def report(self):\n        rows = self.db.execute('''SELECT m.name, b.title FROM loans l\n            JOIN members m ON m.id=l.member_id JOIN books b ON b.id=l.book_id\n            WHERE l.returned=0 ORDER BY m.name''').fetchall()\n        return rows\n\nlib = Library()\npy = lib.add_book('Python للمبتدئين', 1)\nsql = lib.add_book('SQL بسهولة', 2)\nweb = lib.add_book('تصميم الويب', 1)\nali = lib.add_member('Ali')\nsara = lib.add_member('Sara')\n\nlib.borrow(py, ali)\nlib.borrow(sql, ali)\n\ndef attempt(label, fn):\n    try:\n        fn()\n        print('OK  ', label)\n    except LibraryError as e:\n        print('خطأ ', label, '->', e)\n\nattempt('علي يستعير كتاب ثالث', lambda: lib.borrow(web, ali))\nattempt('سارة تستعير نفس كتاب بايثون', lambda: lib.borrow(py, sara))\nattempt('علي يرجّع بايثون', lambda: lib.return_book(py, ali))\nattempt('سارة تستعير بايثون', lambda: lib.borrow(py, sara))\nattempt('إرجاع بدون استعارة', lambda: lib.return_book(web, sara))\n\nprint('--- تقرير الاستعارات النشطة ---')\nfor name, title in lib.report():\n    print(name, '|', title)\n\nassert lib.active_loans(ali) == 1\nassert lib.active_loans(sara) == 1\nprint('كل الاختبارات نجحت')")],
 mistakes=[("بناء استعلام SQL بدمج نص المستخدم مباشرة","استخدم دايمًا ? والمعاملات علشان تتجنب SQL Injection."),("وضع كل المنطق في ملف واحد من غير دوال","قسّمه لـ class ودوال علشان تختبر كل جزء.")],
 task="زوّد method اسمها popular() ترجع عنوان أكتر كتاب استعارة (من جدول loans)، واختبرها.",
 starter="# استخدم نظام المكتبة من المثال، وزوّد popular() داخل class Library\n",
 solution="import sqlite3\n\nclass Library:\n    def __init__(self):\n        self.db = sqlite3.connect(':memory:')\n        self.db.executescript('CREATE TABLE books(id INTEGER PRIMARY KEY, title TEXT); CREATE TABLE loans(book_id INTEGER);')\n    def popular(self):\n        row = self.db.execute('SELECT b.title, COUNT(*) c FROM loans l JOIN books b ON b.id=l.book_id GROUP BY b.id ORDER BY c DESC LIMIT 1').fetchone()\n        return row[0] if row else None\n\nlib = Library()\nlib.db.execute(\"INSERT INTO books(title) VALUES ('A'), ('B')\")\nlib.db.execute('INSERT INTO loans VALUES (1), (2), (2)')\nprint(lib.popular())\nassert lib.popular() == 'B'",
 quiz=[("ليه نستخدم ? في استعلامات SQL؟",["أسرع","لحماية من SQL Injection","لتلوين الكود","لتصغير الملف"],1,"المعاملات بتمنع حقن SQL."),
       ("ليه نعمل class Library؟",["علشان الشكل","لتنظيم المنطق","علشان الحجم","لا سبب"],1,"التنظيم والاختبار."),
       ("إيه فايدة الخطأ المخصص LibraryError؟",["بيمسح","بيفرّق أخطاء المشروع عن أخطاء النظام","بيسرّع","بيحفظ"],1,"بيسهل التعامل مع أخطاء قواعد المشروع."),
       ("ماذا يعني ':memory:' في SQLite؟",["ملف على الهارد","قاعدة بيانات في الذاكرة مؤقتة","شبكة","كلمة سر"],1,"البيانات بتضيع بعد انتهاء البرنامج.")],
 summary=["مشروع كامل = تصميم + منطق + أخطاء + اختبارات + تقرير.","SQLite جاهزة مع Python.","استخدم معاملات SQL دايمًا."],
 homework="حوّل نظام المكتبة لقاعدة بيانات في ملف حقيقي library.db، وضيف واجهة نصية بسيطة تقرا الأوامر."
)
