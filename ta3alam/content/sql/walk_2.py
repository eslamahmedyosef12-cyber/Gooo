# -*- coding: utf-8 -*-
# شرح سطر بسطر لأمثلة كورس SQL — الدروس 3 إلى 6
W = {}

W['sql_l3'] = {
 0: [
  ('.headers on', 'إظهار أسماء الأعمدة في أداة sqlite3.'),
  ('CREATE TABLE students (name TEXT, score INTEGER);', 'جدول بسيط.'),
  ('INSERT INTO students VALUES', 'بداية الصفوف.'),
  ('  ("يوسف", 88), ("علي", 62), ("منى", 95), ("سارة", 74);', 'أربع صفوف في سطر واحد.'),
  ('SELECT name, score FROM students ORDER BY score DESC;', 'ORDER BY بترتب. DESC معناها من الأكبر للأصغر.'),
  ('SELECT name, score FROM students ORDER BY score ASC;', 'ASC معناها من الأصغر للأكبر (وهي الافتراضية).'),
  ('SELECT name FROM students ORDER BY name;', 'ترتيب أبجدي حسب الاسم.'),
 ],
 1: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('CREATE TABLE products (name TEXT, price REAL);', 'جدول منتجات.'),
  ('INSERT INTO products VALUES', 'بداية الصفوف.'),
  ('  ("كيبورد", 250), ("ماوس", 80), ("شاشة", 1800), ("قلم", 10), ("شنطة", 300);', 'خمس منتجات.'),
  ('SELECT name, price FROM products ORDER BY price DESC LIMIT 3;', 'LIMIT 3 معناها (أول 3 نتايج بس): أغلى تلات منتجات.'),
  ('SELECT name, price FROM products ORDER BY price DESC LIMIT 2 OFFSET 2;', 'OFFSET 2 معناها (اتخطى أول صفين) وبعدين هات 2. دي طريقة الترقيم بين الصفحات.'),
  ('SELECT name, price FROM products ORDER BY price ASC LIMIT 1;', 'أرخص منتج واحد.'),
 ],
}

W['sql_l4'] = {
 0: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('CREATE TABLE products (name TEXT, price REAL, qty INTEGER, category TEXT);', 'جدول بأربع أعمدة.'),
  ('INSERT INTO products VALUES', 'بداية الصفوف.'),
  ('  ("كيبورد", 250, 2, "إلكترونيات"),', 'منتج أول.'),
  ('  ("ماوس", 80, 1, "إلكترونيات"),', 'منتج تاني بنفس التصنيف.'),
  ('  ("كتاب", 150, 3, "كتب");', 'منتج تالت بتصنيف مختلف.'),
  ('SELECT DISTINCT category FROM products;', 'DISTINCT بتشيل التكرار: هتطلع إلكترونيات وكتب بس.'),
  ('SELECT name, price, qty, price * qty AS total FROM products;', 'بنعمل عمود محسوب بالضرب، و AS بتسميه total.'),
  ('SELECT name, ROUND(price * 1.14, 2) AS "بعد الضريبة" FROM products;', 'ROUND بتقرب لعدد خانات محدد. 1.14 معناها زيادة 14% ضريبة.'),
 ],
 1: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('CREATE TABLE users (name TEXT, city TEXT);', 'جدول مستخدمين.'),
  ('INSERT INTO users VALUES', 'بداية الصفوف.'),
  ('  ("يوسف", "القاهرة"), ("منى", "الجيزة");', 'صفين.'),
  ('SELECT UPPER(name) AS upper_name, LENGTH(name) AS len FROM users;', 'UPPER بتحول الحروف الإنجليزية لكبيرة، و LENGTH بترجع عدد الحروف (أو البايتات للعربي).'),
  ('SELECT name || " - " || city AS "الاسم والمكان" FROM users;', '|| معناها (ضم النصوص): بندمج الاسم والمكان في عمود واحد.'),
  ('SELECT name, ROUND(88.567, 1) AS rounded, ABS(-42) AS absolute FROM users;', 'ROUND لتقريب رقم، و ABS للقيمة المطلقة (بدون إشارة).'),
 ],
}

W['sql_l5'] = {
 0: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('CREATE TABLE users (name TEXT, email TEXT);', 'جدول فيه عمود ممكن يكون فاضي.'),
  ('INSERT INTO users VALUES', 'بداية الصفوف.'),
  ('  ("يوسف", "a@b.com"),', 'صف بقيمة.'),
  ('  ("علي", NULL),', 'NULL معناها (مفيش قيمة) ودي مش نص فاضي ولا صفر.'),
  ('  ("منى", NULL);', 'صف تاني بـNULL.'),
  ('SELECT name FROM users WHERE email IS NULL;', 'بنفحص NULL بـ IS NULL مش بعلامة =، لأن NULL مش بتتساوى مع أي حاجة.'),
  ('SELECT name FROM users WHERE email IS NOT NULL;', 'اللي عنده إيميل.'),
  ('SELECT name FROM users WHERE email = NULL;', 'الطريقة دي غلط وما بترجعش أي صف. لازم IS NULL.'),
  ('SELECT COUNT(*) AS total, COUNT(email) AS with_email FROM users;', 'COUNT(*) بتعد كل الصفوف، و COUNT(email) بتعد القيم الموجودة بس، فبتتخطى NULL.'),
 ],
 1: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('CREATE TABLE products (name TEXT, price REAL, discount REAL);', 'جدول فيه عمود خصم ممكن يكون NULL.'),
  ('INSERT INTO products VALUES', 'بداية الصفوف.'),
  ('  ("كيبورد", 250, 20),', 'منتج بخصم.'),
  ('  ("ماوس", 80, NULL),', 'منتج من غير خصم.'),
  ('  ("شاشة", 1800, 100);', 'منتج بخصم كبير.'),
  ('SELECT name, COALESCE(discount, 0) AS discount FROM products;', 'COALESCE بترجع أول قيمة مش NULL: يعني لو الخصم NULL بنستخدم صفر.'),
  ('SELECT name, price - COALESCE(discount, 0) AS net FROM products;', 'بنحسب السعر بعد الخصم بأمان.'),
  ('SELECT name, IFNULL(discount, "بدون خصم") AS d FROM products;', 'IFNULL زي COALESCE بس لقيمتين، وبتقبل نص بديل كمان.'),
 ],
}

W['sql_l6'] = {
 0: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('CREATE TABLE students (id INTEGER PRIMARY KEY, name TEXT, score INTEGER);', 'PRIMARY KEY معناها (المفتاح الأساسي): رقم فريد لكل صف وبيتولد تلقائيًا.'),
  ('INSERT INTO students (name, score) VALUES ("يوسف", 88);', 'بنحدد الأعمدة، فالمفتاح بيتولد لوحده.'),
  ('INSERT INTO students (name, score) VALUES ("علي", 62), ("منى", 95);', 'صفين في أمر واحد.'),
  ('SELECT * FROM students;', 'بنشوف الجدول.'),
  ('UPDATE students SET score = 90 WHERE name = "يوسف";', 'UPDATE بيعدل. SET بتحدد القيمة الجديدة، و WHERE بتحدد الصف. من غير WHERE كل الصفوف هتتعدل.'),
  ('SELECT * FROM students WHERE name = "يوسف";', 'بنشوف التعديل.'),
  ('UPDATE students SET score = score + 5;', 'بنزود 5 لكل الصفوف، لأن مفيش WHERE.'),
  ('SELECT name, score FROM students;', 'بنشوف النتيجة.'),
 ],
 1: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('CREATE TABLE logs (id INTEGER PRIMARY KEY, msg TEXT);', 'جدول سجل.'),
  ('INSERT INTO logs (msg) VALUES ("دخل"), ("فتح درس"), ("خطأ"), ("خرج");', 'أربع صفوف.'),
  ('SELECT * FROM logs;', 'بنشوفهم.'),
  ('DELETE FROM logs WHERE msg = "خطأ";', 'DELETE بيحذف الصفوف اللي تحقق الشرط بس. من غير WHERE هيمسح الجدول كله.'),
  ('SELECT COUNT(*) AS remaining FROM logs;', 'فاضل تلاتة.'),
  ('DELETE FROM logs WHERE id = 1;', 'حذف برقم الصف.'),
  ('SELECT * FROM logs;', 'فاضل صفين.'),
 ],
}
