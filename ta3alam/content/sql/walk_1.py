# -*- coding: utf-8 -*-
# شرح سطر بسطر لأمثلة كورس SQL — الدروس 1 و2
W = {}

W['sql_l1'] = {
 0: [
  ('CREATE TABLE students (name TEXT, score INTEGER);', 'CREATE TABLE بتبني جدول. بين الأقواس أسماء الأعمدة وأنواعها: TEXT للنصوص و INTEGER للأعداد الصحيحة.'),
  ('INSERT INTO students VALUES ("يوسف", 88), ("علي", 62), ("منى", 95);', 'INSERT INTO بيضيف صفوف. كل قوس فيه صف واحد، والقيم بترتيب الأعمدة.'),
  ('SELECT * FROM students;', 'SELECT للقراءة. * معناها (كل الأعمدة)، و FROM بتحدد الجدول. النتيجة تلات صفوف.'),
 ],
 1: [
  ('.headers on', 'أمر في أداة sqlite3 مش SQL نفسه: بيخلي النتيجة تظهر بأسماء الأعمدة فوقها.'),
  ('CREATE TABLE books (title TEXT, price REAL, pages INTEGER);', 'REAL نوع للأرقام العشرية، INTEGER للأعداد الصحيحة.'),
  ('INSERT INTO books VALUES ("تعلم SQL", 150.5, 320), ("قواعد البيانات", 200, 450);', 'بنضيف كتابين في أمر واحد.'),
  ('SELECT title, price FROM books;', 'بنختار عمودين بس بدل كل الأعمدة. الاختيار الأنسب أسرع وأوضح.'),
  ('SELECT title AS "اسم الكتاب", price AS "السعر" FROM books;', 'AS بتغير اسم العمود في النتيجة بس، والبيانات زي ما هي.'),
 ],
}

W['sql_l2'] = {
 0: [
  ('.headers on', 'أمر أداة sqlite3 لإظهار أسماء الأعمدة.'),
  ('CREATE TABLE students (name TEXT, score INTEGER, city TEXT);', 'جدول فيه تلات أعمدة.'),
  ('INSERT INTO students VALUES', 'بداية إدخال صفوف متعددة.'),
  ('  ("يوسف", 88, "القاهرة"),', 'صف أول.'),
  ('  ("علي", 62, "الجيزة"),', 'صف تاني.'),
  ('  ("منى", 95, "القاهرة"),', 'صف تالت.'),
  ('  ("سارة", 74, "الإسكندرية");', 'صف رابع، والفاصلة المنقوطة بتنتهي الأمر.'),
  ('SELECT * FROM students WHERE score > 80;', 'WHERE بتفلتر الصفوف. النتيجة يوسف ومنى.'),
  ('SELECT name, score FROM students WHERE city = "القاهرة" AND score >= 80;', 'AND معناها (الشرطين لازم يتحققوا). النتيجة يوسف ومنى.'),
  ('SELECT name FROM students WHERE city = "القاهرة" OR score > 90;', 'OR معناها (واحد منهم يكفي): القاهريين أو أي حد فوق 90.'),
 ],
 1: [
  ('.headers on', 'إظهار أسماء الأعمدة.'),
  ('CREATE TABLE products (name TEXT, price REAL, category TEXT);', 'جدول منتجات.'),
  ('INSERT INTO products VALUES', 'بداية الصفوف.'),
  ('  ("كيبورد", 250, "إلكترونيات"),', 'منتج أول.'),
  ('  ("ماوس", 80, "إلكترونيات"),', 'منتج تاني.'),
  ('  ("كتاب SQL", 150, "كتب"),', 'منتج تالت.'),
  ('  ("شاشة", 1800, "إلكترونيات"),', 'منتج رابع.'),
  ('  ("قلم", 10, "أدوات");', 'منتج خامس.'),
  ('SELECT name, price FROM products WHERE price BETWEEN 100 AND 300;', 'BETWEEN معناها (بين القيمتين شامل الطرفين).'),
  ('SELECT name FROM products WHERE category IN ("كتب", "أدوات");', 'IN معناها (القيمة من ضمن القائمة دي).'),
  ('SELECT name FROM products WHERE name LIKE "%SQL%";', 'LIKE للمطابقة الجزئية. % معناها (أي حروف)، فبيدور على أي اسم فيه SQL.'),
  ('SELECT name FROM products WHERE name LIKE "%ة";', 'بيدور على أي اسم آخره حرف التاء المربوطة.'),
  ('SELECT name, price FROM products WHERE NOT category = "إلكترونيات";', 'NOT بتعكس الشرط: كل حاجة مش إلكترونيات.'),
 ],
}
