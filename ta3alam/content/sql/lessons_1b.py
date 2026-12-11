# -*- coding: utf-8 -*-
import sys,os
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from _common import mk,q
def C(*lines): return '\n'.join(lines)
H='.headers on'
L={}

L['sql_l2']=mk('الفلترة بـWHERE',
 'WHERE بتختار الصفوف اللي تحقق شرط. بيها تجيب الطلاب الناجحين أو المنتجات الغالية بس.',
 'WHERE score > 70. المقارنات: = و!= و<> و> و< و>= و<=. AND وOR وNOT للجمع. BETWEEN للنطاق، IN لقائمة قيم، LIKE للبحث في النصوص مع % (أي حروف) و_ (حرف واحد).',
 [('WHERE','شرط الصفوف.'),('AND','و.'),('OR','أو.'),('BETWEEN','بين قيمتين.'),('IN','ضمن قائمة.'),('LIKE','بحث بنمط.')],
 ['فلتر برقم.','اجمع شرطين.','استخدم BETWEEN.','جرب LIKE.'],
 [('شروط بسيطة',C(H,'CREATE TABLE students (name TEXT, score INTEGER, city TEXT);','INSERT INTO students VALUES','  ("يوسف", 88, "القاهرة"),','  ("علي", 62, "الجيزة"),','  ("منى", 95, "القاهرة"),','  ("سارة", 74, "الإسكندرية");','','SELECT * FROM students WHERE score > 80;','','SELECT name, score FROM students WHERE city = "القاهرة" AND score >= 80;','','SELECT name FROM students WHERE city = "القاهرة" OR score > 90;')),
  ('BETWEEN وIN وLIKE',C(H,'CREATE TABLE products (name TEXT, price REAL, category TEXT);','INSERT INTO products VALUES','  ("كيبورد", 250, "إلكترونيات"),','  ("ماوس", 80, "إلكترونيات"),','  ("كتاب SQL", 150, "كتب"),','  ("شاشة", 1800, "إلكترونيات"),','  ("قلم", 10, "أدوات");','','SELECT name, price FROM products WHERE price BETWEEN 100 AND 300;','','SELECT name FROM products WHERE category IN ("كتب", "أدوات");','','SELECT name FROM products WHERE name LIKE "%SQL%";','','SELECT name FROM products WHERE name LIKE "%ة";','','SELECT name, price FROM products WHERE NOT category = "إلكترونيات";'))],
 [('نسيان علامات النص','name = "يوسف" بعلامات تنصيص.'),
  ('استخدام AND مع OR بدون أقواس','الأولوية بتلخبط النتيجة. استخدم أقواس.')],
 'اعمل جدول موظفين واقرأ اللي راتبهم بين 4000 و8000 في القاهرة.',
 'CREATE TABLE employees (name TEXT, salary REAL, city TEXT);\n-- اكتب هنا',
 C(H,'CREATE TABLE employees (name TEXT, salary REAL, city TEXT);','INSERT INTO employees VALUES','  ("يوسف", 5000, "القاهرة"),','  ("منى", 7000, "القاهرة"),','  ("علي", 3000, "الجيزة");','','SELECT name, salary FROM employees WHERE salary BETWEEN 4000 AND 8000 AND city = "القاهرة";'),
 [q('الفلترة بـ؟',['WHERE','FILTER','IF','HAVING'],0,'WHERE.'),q('النطاق بـ؟',['BETWEEN','RANGE','FROM','IN'],0,'BETWEEN.'),q('قائمة قيم بـ؟',['IN','ON','AT','ANY'],0,'IN.'),q('البحث في النص بـ؟',['LIKE','MATCH','SEARCH','FIND'],0,'LIKE.')],
 ['WHERE للفلترة.','AND/OR للجمع.','LIKE للبحث.'],
 'اعمل جدول منتجات واقرأ اللي اسمه فيه "book" أو سعره أقل من 100.',['يستخدم WHERE.','يستخدم LIKE وOR.','يطبع النتائج.'],25)

L['sql_l3']=mk('الترتيب والحد',
 'ORDER BY بترتب النتايج، وLIMIT بتاخد أول عدد صفوف. بيهم في التقارير وأعلى/أقل القيم.',
 'ORDER BY score DESC للتنازلي، ASC للتصاعدي (افتراضي). الترتيب بأكتر من عمود: ORDER BY city, score DESC. LIMIT 3 لأول 3 صفوف، وOFFSET للتخطي. NULL بتظهر في الأول أو الآخر حسب الترتيب.',
 [('ORDER BY','ترتيب.'),('ASC','تصاعدي.'),('DESC','تنازلي.'),('LIMIT','حد الصفوف.'),('OFFSET','تخطي.')],
 ['رتب تصاعدي.','رتب تنازلي.','خد أول 3.','جرب OFFSET.'],
 [('ترتيب',C(H,'CREATE TABLE students (name TEXT, score INTEGER);','INSERT INTO students VALUES','  ("يوسف", 88), ("علي", 62), ("منى", 95), ("سارة", 74);','','SELECT name, score FROM students ORDER BY score DESC;','','SELECT name, score FROM students ORDER BY score ASC;','','SELECT name FROM students ORDER BY name;')),
  ('حد وتخطي',C(H,'CREATE TABLE products (name TEXT, price REAL);','INSERT INTO products VALUES','  ("كيبورد", 250), ("ماوس", 80), ("شاشة", 1800), ("قلم", 10), ("شنطة", 300);','','SELECT name, price FROM products ORDER BY price DESC LIMIT 3;','','SELECT name, price FROM products ORDER BY price DESC LIMIT 2 OFFSET 2;','','SELECT name, price FROM products ORDER BY price ASC LIMIT 1;'))],
 [('نسيان DESC','الترتيب الافتراضي تصاعدي فبتاخد أقل القيم.'),
  ('LIMIT قبل ORDER BY','النتيجة عشوائية. رتب الأول.')],
 'اعمل جدول درجات واطبع أعلى 3 طلاب.',
 'CREATE TABLE scores (name TEXT, score INTEGER);\n-- اكتب هنا',
 C(H,'CREATE TABLE scores (name TEXT, score INTEGER);','INSERT INTO scores VALUES','  ("يوسف", 88), ("علي", 62), ("منى", 95), ("سارة", 74);','','SELECT name, score FROM scores ORDER BY score DESC LIMIT 3;'),
 [q('الترتيب بـ؟',['ORDER BY','SORT BY','GROUP BY','ARRANGE'],0,'ORDER BY.'),q('التنازلي بـ؟',['DESC','ASC','DOWN','REV'],0,'DESC.'),q('حد الصفوف بـ؟',['LIMIT','TOP','MAX','ROWS'],0,'LIMIT.'),q('التخطي بـ؟',['OFFSET','SKIP','START','AFTER'],0,'OFFSET.')],
 ['ORDER BY للترتيب.','DESC/ASC للاتجاه.','LIMIT للحد.'],
 'اطبع أرخص 2 منتجات بعد ترتيب الأسعار.',['يستخدم ORDER BY.','يستخدم LIMIT.','يطبع النتيجة.'],20)

L['sql_l4']=mk('DISTINCT والعمليات الحسابية',
 'ممكن تحتاج قيم فريدة، أو تحسب عمود جديد من أعمدة موجودة، زي السعر بعد الضريبة.',
 'SELECT DISTINCT city بيجيب المدن بدون تكرار. العمليات: + و- و* و/ و%. الأعمدة المحسوبة بـAS. الدوال: ROUND وABS وUPPER وLOWER وLENGTH. Concatenation بـ|| في SQLite/Postgres وCONCAT في MySQL.',
 [('DISTINCT','بدون تكرار.'),('ROUND','تقريب.'),('||','وصل نصوص.'),('LENGTH','طول النص.'),('UPPER/LOWER','حالة الحروف.')],
 ['اقرأ قيم فريدة.','احسب عمود جديد.','استخدم ROUND.','وصل نصين.'],
 [('قيم فريدة وحساب',C(H,'CREATE TABLE products (name TEXT, price REAL, qty INTEGER, category TEXT);','INSERT INTO products VALUES','  ("كيبورد", 250, 2, "إلكترونيات"),','  ("ماوس", 80, 1, "إلكترونيات"),','  ("كتاب", 150, 3, "كتب");','','SELECT DISTINCT category FROM products;','','SELECT name, price, qty, price * qty AS total FROM products;','','SELECT name, ROUND(price * 1.14, 2) AS "بعد الضريبة" FROM products;')),
  ('نصوص ودوال',C(H,'CREATE TABLE users (name TEXT, city TEXT);','INSERT INTO users VALUES','  ("يوسف", "القاهرة"), ("منى", "الجيزة");','','SELECT UPPER(name) AS upper_name, LENGTH(name) AS len FROM users;','','SELECT name || " - " || city AS "الاسم والمكان" FROM users;','','SELECT name, ROUND(88.567, 1) AS rounded, ABS(-42) AS absolute FROM users;'))],
 [('نسيان AS للعمود المحسوب','الاسم بيبقى تعبير غريب.'),
  ('استخدام + لوصل النصوص','في SQL الوصل بـ|| أو CONCAT مش +.')],
 'اعمل جدول منتجات واطبع الأسماء بخط كبير والسعر بعد خصم 10%.',
 'CREATE TABLE products (name TEXT, price REAL);\n-- اكتب هنا',
 C(H,'CREATE TABLE products (name TEXT, price REAL);','INSERT INTO products VALUES ("كيبورد", 250), ("ماوس", 80);','','SELECT UPPER(name) AS n, ROUND(price * 0.9, 2) AS after_discount FROM products;'),
 [q('بدون تكرار بـ؟',['DISTINCT','UNIQUE','ONLY','GROUP'],0,'DISTINCT.'),q('التقريب بـ؟',['ROUND','FLOOR','CEIL','TRUNC'],0,'ROUND.'),q('وصل النصوص بـ؟',['||','+','&','.'],0,'||.'),q('طول النص بـ؟',['LENGTH','SIZE','COUNT','LEN'],0,'LENGTH.')],
 ['DISTINCT للتفريد.','العمليات في SELECT.','ROUND للأرقام.'],
 'اطبع المدن الفريدة وعدد سكان أعلى مدينة.',['يستخدم DISTINCT.','يحسب عمود.','يطبع النتائج.'],25)

L['sql_l5']=mk('NULL والقيم الفاضية',
 'NULL معناها "مفيش قيمة"، وهي مش صفر ولا نص فاضي. التعامل الغلط معاها بيسبب نتايج غلط.',
 'IS NULL وIS NOT NULL للفحص. = NULL مش بيشتغل أبدًا. COALESCE(col, "بديل") بترجع أول قيمة غير NULL. IFNULL في SQLite، وNULLIF. الدوال التجميعية بتتجاهل NULL (زي AVG).',
 [('NULL','مفيش قيمة.'),('IS NULL','فحص الفراغ.'),('COALESCE','أول قيمة غير فاضية.'),('IFNULL','بديل في SQLite.'),('NULLIF','تحويل لقيمة فاضية.')],
 ['افحص NULL.','استخدم COALESCE.','احسب متوسط.','جرب = NULL.'],
 [('فحص NULL',C(H,'CREATE TABLE users (name TEXT, email TEXT);','INSERT INTO users VALUES','  ("يوسف", "a@b.com"),','  ("علي", NULL),','  ("منى", NULL);','','SELECT name FROM users WHERE email IS NULL;','','SELECT name FROM users WHERE email IS NOT NULL;','','SELECT name FROM users WHERE email = NULL;','','SELECT COUNT(*) AS total, COUNT(email) AS with_email FROM users;')),
  ('COALESCE',C(H,'CREATE TABLE products (name TEXT, price REAL, discount REAL);','INSERT INTO products VALUES','  ("كيبورد", 250, 20),','  ("ماوس", 80, NULL),','  ("شاشة", 1800, 100);','','SELECT name, COALESCE(discount, 0) AS discount FROM products;','','SELECT name, price - COALESCE(discount, 0) AS net FROM products;','','SELECT name, IFNULL(discount, "بدون خصم") AS d FROM products;'))],
 [('استخدام = NULL','دايمًا false. استخدم IS NULL.'),
  ('افتراض إن NULL صفر','AVG وSUM بيتجاهلوا NULL.')],
 'اعمل جدول طلاب واطبع اللي درجتهم فاضية واستخدم COALESCE لعرض 0.',
 'CREATE TABLE students (name TEXT, score INTEGER);\n-- اكتب هنا',
 C(H,'CREATE TABLE students (name TEXT, score INTEGER);','INSERT INTO students VALUES ("يوسف", 88), ("علي", NULL);','','SELECT name, COALESCE(score, 0) AS score FROM students;','','SELECT name FROM students WHERE score IS NULL;'),
 [q('فحص الفراغ بـ؟',['IS NULL','= NULL','== NULL','NULL()'],0,'IS NULL.'),q('أول قيمة غير فاضية بـ؟',['COALESCE','IFNULL only','NVL only','FIRST'],0,'COALESCE.'),q('= NULL بترجع؟',['مفيش صفوف','كل الصفوف','خطأ','NULL فقط'],0,'مفيش صفوف.'),q('COUNT(عمود فيه NULL) بتعد؟',['القيم غير الفاضية','كل الصفوف','الصفر','خطأ'],0,'غير الفاضية.')],
 ['NULL مش صفر.','IS NULL للفحص.','COALESCE للبديل.'],
 'اعمل جدول منتجات واطبع السعر بعد الخصم مع تجاهل الخصم الفاضي.',['يستخدم COALESCE.','يفحص NULL.','يطبع النتائج.'],25)

L['sql_l6']=mk('إضافة وتعديل وحذف',
 'SELECT للقراءة، لكن INSERT وUPDATE وDELETE بيغيروا البيانات. لازم تكون حذر جدًا فيها.',
 'INSERT INTO t (cols) VALUES (...). إدخال كتير في مرة: VALUES (...), (...). UPDATE t SET col = value WHERE ... (نسيان WHERE بيعدل كل الصفوف!). DELETE FROM t WHERE ... (نسيان WHERE بيمسح الجدول كله). RETURNING في SQLite 3.35+ بترجع الصفوف المتأثرة.',
 [('INSERT','إضافة صفوف.'),('UPDATE','تعديل.'),('DELETE','حذف.'),('WHERE','شرط التعديل.'),('RETURNING','إرجاع المتأثر.')],
 ['ضيف صفوف.','عدل صف.','احذف صف.','تحقق قبل وبعد.'],
 [('إضافة وتعديل',C(H,'CREATE TABLE students (id INTEGER PRIMARY KEY, name TEXT, score INTEGER);','INSERT INTO students (name, score) VALUES ("يوسف", 88);','INSERT INTO students (name, score) VALUES ("علي", 62), ("منى", 95);','','SELECT * FROM students;','','UPDATE students SET score = 90 WHERE name = "يوسف";','','SELECT * FROM students WHERE name = "يوسف";','','UPDATE students SET score = score + 5;','','SELECT name, score FROM students;')),
  ('حذف',C(H,'CREATE TABLE logs (id INTEGER PRIMARY KEY, msg TEXT);','INSERT INTO logs (msg) VALUES ("دخل"), ("فتح درس"), ("خطأ"), ("خرج");','','SELECT * FROM logs;','','DELETE FROM logs WHERE msg = "خطأ";','','SELECT COUNT(*) AS remaining FROM logs;','','DELETE FROM logs WHERE id = 1;','','SELECT * FROM logs;'))],
 [('نسيان WHERE في UPDATE','كل الصفوف هتتعدل. اعمل SELECT بنفس الشرط الأول.'),
  ('نسيان WHERE في DELETE','كل البيانات هتتمسح.')],
 'اعمل جدول مهام: ضيف 3، عدل واحدة لخلصت، احذف واحدة.',
 'CREATE TABLE tasks (id INTEGER PRIMARY KEY, title TEXT, done INTEGER);\n-- اكتب هنا',
 C(H,'CREATE TABLE tasks (id INTEGER PRIMARY KEY, title TEXT, done INTEGER);','INSERT INTO tasks (title, done) VALUES ("مراجعة", 0), ("تمرين", 0), ("مشروع", 0);','UPDATE tasks SET done = 1 WHERE title = "مراجعة";','DELETE FROM tasks WHERE title = "تمرين";','SELECT * FROM tasks;'),
 [q('الإضافة بـ؟',['INSERT','ADD','PUT','APPEND'],0,'INSERT.'),q('التعديل بـ؟',['UPDATE','SET','EDIT','CHANGE'],0,'UPDATE.'),q('الحذف بـ؟',['DELETE','REMOVE','DROP','CLEAR'],0,'DELETE.'),q('نسيان WHERE في DELETE بيعمل؟',['يمسح كل الصفوف','مفيش حاجة','يحذف الجدول','خطأ'],0,'يمسح كل الصفوف.')],
 ['INSERT/UPDATE/DELETE.','WHERE ضروري.','تحقق بـSELECT.'],
 'ضيف 3 منتجات وعدل سعر واحد واحذف واحد واطبع الجدول.',['يستخدم INSERT.','يستخدم UPDATE وDELETE.','يطبع النتائج.'],25)
