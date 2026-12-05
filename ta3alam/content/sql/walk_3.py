# -*- coding: utf-8 -*-
# شرح سطر بسطر لأمثلة كورس SQL — الدروس 7 إلى 10
W = {}

W['sql_l7'] = {
 0: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('CREATE TABLE students (name TEXT, score INTEGER);', 'جدول بسيط.'),
  ('INSERT INTO students VALUES', 'بداية الصفوف.'),
  ('  ("يوسف", 88), ("علي", 62), ("منى", 95), ("سارة", 74);', 'أربع صفوف.'),
  ('SELECT COUNT(*) AS عدد, SUM(score) AS مجموع, AVG(score) AS متوسط FROM students;', 'دوال تجميعية: COUNT بتعد الصفوف، SUM بتجمع، AVG بتحسب المتوسط. كلها بترجع صف واحد.'),
  ('SELECT ROUND(AVG(score), 1) AS متوسط_مقرب, MIN(score) AS أقل, MAX(score) AS أعلى FROM students;', 'MIN و MAX للأقل والأعلى، و ROUND لتقريب المتوسط.'),
 ],
 1: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('CREATE TABLE orders (id INTEGER PRIMARY KEY, customer TEXT, amount REAL);', 'جدول طلبات.'),
  ('INSERT INTO orders (customer, amount) VALUES', 'بداية الصفوف.'),
  ('  ("يوسف", 250), ("يوسف", 100), ("منى", 400), ("علي", NULL);', 'أربع طلبات، وآخر واحد مبلغه NULL.'),
  ('SELECT COUNT(*) AS صفوف, COUNT(amount) AS مبالغ, COUNT(DISTINCT customer) AS عملاء FROM orders;', 'COUNT(*) بيعد كل الصفوف، COUNT(amount) بيتخطى NULL، و COUNT(DISTINCT) بيعد القيم المختلفة بس.'),
  ('SELECT SUM(amount) AS إجمالي, ROUND(AVG(amount), 2) AS متوسط FROM orders;', 'AVG بتتجاهل NULL كمان، فالمتوسط على 3 مبالغ مش 4.'),
  ('SELECT GROUP_CONCAT(customer) AS العملاء FROM orders;', 'GROUP_CONCAT بتجمع القيم في نص واحد مفصول بفواصل.'),
 ],
}

W['sql_l8'] = {
 0: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('CREATE TABLE products (name TEXT, category TEXT, price REAL);', 'جدول منتجات بتصنيف.'),
  ('INSERT INTO products VALUES', 'بداية الصفوف.'),
  ('  ("كيبورد", "إلكترونيات", 250),', 'منتج أول.'),
  ('  ("ماوس", "إلكترونيات", 80),', 'منتج تاني بنفس التصنيف.'),
  ('  ("كتاب SQL", "كتب", 150),', 'كتاب.'),
  ('  ("كتاب PHP", "كتب", 200),', 'كتاب تاني.'),
  ('  ("قلم", "أدوات", 10);', 'أداة.'),
  ('SELECT category, COUNT(*) AS عدد, SUM(price) AS مجموع FROM products GROUP BY category;', 'GROUP BY بتجمع الصفوف في مجموعات حسب التصنيف، والدوال بتتحسب لكل مجموعة لوحدها.'),
  ('SELECT category, ROUND(AVG(price), 2) AS متوسط FROM products GROUP BY category ORDER BY متوسط DESC;', 'بنرتب النتيجة بالمتوسط، وتقدر ترتب باسم العمود البديل.'),
 ],
 1: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('CREATE TABLE sales (city TEXT, category TEXT, amount REAL);', 'جدول مبيعات.'),
  ('INSERT INTO sales VALUES', 'بداية الصفوف.'),
  ('  ("القاهرة", "كتب", 500),', 'صف.'),
  ('  ("القاهرة", "إلكترونيات", 1500),', 'صف.'),
  ('  ("الجيزة", "كتب", 300),', 'صف.'),
  ('  ("الجيزة", "إلكترونيات", 900);', 'صف.'),
  ('SELECT city, SUM(amount) AS إجمالي FROM sales GROUP BY city;', 'تجميع بمستوى واحد: إجمالي كل مدينة.'),
  ('SELECT city, category, SUM(amount) AS إجمالي FROM sales GROUP BY city, category ORDER BY city, إجمالي DESC;', 'تجميع بمستويين: مدينة وتصنيف جواها.'),
 ],
}

W['sql_l9'] = {
 0: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('CREATE TABLE products (name TEXT, category TEXT, price REAL);', 'جدول منتجات.'),
  ('INSERT INTO products VALUES', 'بداية الصفوف.'),
  ('  ("كيبورد", "إلكترونيات", 250),', 'منتج.'),
  ('  ("ماوس", "إلكترونيات", 80),', 'منتج.'),
  ('  ("كتاب SQL", "كتب", 150),', 'كتاب.'),
  ('  ("كتاب PHP", "كتب", 200),', 'كتاب.'),
  ('  ("قلم", "أدوات", 10);', 'أداة.'),
  ('SELECT category, SUM(price) AS مجموع FROM products GROUP BY category HAVING SUM(price) > 200;', 'HAVING بتفلتر بعد التجميع. WHERE بتفلتر الصفوف قبل التجميع، و HAVING بتفلتر المجموعات بعده.'),
  ('SELECT category, COUNT(*) AS عدد FROM products GROUP BY category HAVING COUNT(*) >= 2;', 'التصنيفات اللي فيها منتجين أو أكتر.'),
 ],
 1: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('CREATE TABLE orders (customer TEXT, amount REAL, status TEXT);', 'جدول طلبات بحالة.'),
  ('INSERT INTO orders VALUES', 'بداية الصفوف.'),
  ('  ("يوسف", 250, "مدفوع"),', 'طلب مدفوع.'),
  ('  ("يوسف", 100, "ملغي"),', 'طلب ملغي.'),
  ('  ("منى", 400, "مدفوع"),', 'طلب مدفوع.'),
  ('  ("علي", 150, "مدفوع");', 'طلب مدفوع.'),
  ('SELECT customer, SUM(amount) AS إجمالي FROM orders WHERE status = "مدفوع" GROUP BY customer;', 'WHERE بتشيل الملغي قبل التجميع، فالمجاميع على المدفوع بس.'),
  ('SELECT customer, SUM(amount) AS إجمالي FROM orders WHERE status = "مدفوع" GROUP BY customer HAVING SUM(amount) > 200;', 'بعد التجميع بنستخدم HAVING عشان نختار العملاء اللي إجماليهم أكبر من 200.'),
 ],
}

W['sql_l10'] = {
 0: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('CREATE TABLE students (id INTEGER PRIMARY KEY, name TEXT);', 'جدول الطلاب.'),
  ('CREATE TABLE scores (student_id INTEGER, subject TEXT, score INTEGER);', 'جدول الدرجات، وفيه عمود بيربط بالطالب.'),
  ('INSERT INTO students VALUES (1, "يوسف"), (2, "علي"), (3, "منى");', 'تلات طلاب.'),
  ('INSERT INTO scores VALUES (1, "SQL", 88), (1, "PHP", 92), (2, "SQL", 62);', 'درجات، ومنى ملهاش درجات.'),
  ('SELECT s.name, sc.subject, sc.score FROM students s JOIN scores sc ON s.id = sc.student_id;', 'JOIN بيربط الجدولين. s و sc أسماء مختصرة للجداول، و ON بتحدد شرط الربط. منى مش هتظهر لأن ملهاش درجات.'),
  ('SELECT s.name, ROUND(AVG(sc.score), 1) AS متوسط FROM students s JOIN scores sc ON s.id = sc.student_id GROUP BY s.name;', 'بنربط ونجمع في نفس الاستعلام: متوسط كل طالب.'),
 ],
 1: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('CREATE TABLE students (id INTEGER PRIMARY KEY, name TEXT);', 'جدول الطلاب.'),
  ('CREATE TABLE scores (student_id INTEGER, subject_id INTEGER, score INTEGER);', 'جدول درجات بيربط بالطالب والمادة بأرقام.'),
  ('CREATE TABLE subjects (id INTEGER PRIMARY KEY, title TEXT);', 'جدول المواد.'),
  ('INSERT INTO students VALUES (1, "يوسف"), (2, "منى");', 'طالبين.'),
  ('INSERT INTO subjects VALUES (10, "SQL"), (11, "PHP");', 'مادتين.'),
  ('INSERT INTO scores VALUES (1, 10, 88), (1, 11, 92), (2, 10, 95);', 'تلات درجات.'),
  ('SELECT st.name, su.title, sc.score', 'بداية استعلام بيربط تلات جداول.'),
  ('FROM scores sc', 'بنبدأ من جدول الدرجات لأنه في النص.'),
  ('JOIN students st ON st.id = sc.student_id', 'ربط أول بالطلاب.'),
  ('JOIN subjects su ON su.id = sc.subject_id', 'ربط تاني بالمواد.'),
  ('ORDER BY st.name, su.title;', 'بنرتب بالاسم ثم المادة.'),
 ],
}
