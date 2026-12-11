# -*- coding: utf-8 -*-
# شرح سطر بسطر لأمثلة كورس SQL — الدروس 15 إلى 18
W = {}

W['sql_l15'] = {
 0: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('CREATE TABLE users (', 'تعريف جدول مستخدمين بقيود.'),
  ('    id INTEGER PRIMARY KEY,', 'المفتاح الأساسي.'),
  ('    email TEXT NOT NULL UNIQUE,', 'UNIQUE معناها (ممنوع التكرار): مفيش مستخدمين بنفس الإيميل.'),
  ('    age INTEGER CHECK (age >= 13),', 'CHECK معناها (شرط لازم يتحقق قبل الحفظ): العمر 13 أو أكتر.'),
  ('    active INTEGER DEFAULT 1', 'قيمة افتراضية.'),
  (');', 'قفلنا الجدول.'),
  ('INSERT INTO users (email, age) VALUES ("a@b.com", 19);', 'إدخال سليم.'),
  ('INSERT INTO users (email, age) VALUES ("c@d.com", 20);', 'إدخال سليم تاني.'),
  ('SELECT * FROM users;', 'بنشوف البيانات، والقيمة الافتراضية اتطبقت.'),
  ('INSERT OR IGNORE INTO users (email, age) VALUES ("a@b.com", 25);', 'إيميل مكرر: OR IGNORE معناها (لو خالف قيد، اتجاهل الأمر من غير خطأ).'),
  ('SELECT changes() AS مكرر_اتضاف;', 'changes() بتقول كام صف اتأثر بآخر أمر: صفر معناها مفيش حاجة اتضافت.'),
  ('INSERT OR IGNORE INTO users (email, age) VALUES ("e@f.com", 10);', 'عمر أقل من 13: مخالف لـCHECK.'),
  ('SELECT changes() AS عمر_غلط_اتضاف;', 'صفر كمان، فالقيد شغال.'),
 ],
 1: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('CREATE TABLE enrollments (', 'جدول تسجيل في كورسات.'),
  ('    student_id INTEGER,', 'رقم الطالب.'),
  ('    course_id INTEGER,', 'رقم الكورس.'),
  ('    UNIQUE (student_id, course_id)', 'قيد فريد على الاتنين مع بعض: الطالب مايتسجلش في نفس الكورس مرتين، لكن ممكن يتسجل في كورسات تانية.'),
  (');', 'قفلنا الجدول.'),
  ('INSERT INTO enrollments VALUES (1, 10);', 'تسجيل أول.'),
  ('INSERT INTO enrollments VALUES (1, 11);', 'نفس الطالب في كورس تاني: مسموح.'),
  ('SELECT * FROM enrollments;', 'بنشوف الصفين.'),
  ('INSERT OR IGNORE INTO enrollments VALUES (1, 10);', 'نفس التركيبة تاني: هتتجاهل.'),
  ('SELECT changes() AS مكرر_اتضاف;', 'صفر: التكرار مرفوض.'),
 ],
}

W['sql_l16'] = {
 0: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT, city TEXT);', 'جدول مستخدمين.'),
  ('INSERT INTO users (email, city) VALUES ("a@b.com", "القاهرة"), ("c@d.com", "الجيزة");', 'صفين.'),
  ('CREATE INDEX idx_users_city ON users(city);', 'INDEX معناها فهرس: هيكل إضافي بيخلي البحث بالعمود ده أسرع بكتير على الجداول الكبيرة.'),
  ('SELECT name FROM sqlite_master WHERE type = "index";', 'sqlite_master جدول فيه تعريفات كل الجداول والفهارس والعروض.'),
  ('EXPLAIN QUERY PLAN SELECT * FROM users WHERE city = "القاهرة";', 'EXPLAIN QUERY PLAN بيقولك الخطة اللي SQLite هتنفذ بيها الاستعلام، وهل هيستخدم الفهرس ولا هيمشي على كل الصفوف.'),
 ],
 1: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('CREATE TABLE accounts (id INTEGER PRIMARY KEY, username TEXT);', 'جدول حسابات.'),
  ('CREATE UNIQUE INDEX idx_username ON accounts(username);', 'فهرس فريد: بيمنع تكرار اسم المستخدم وبيسرّع البحث بيه.'),
  ('INSERT INTO accounts (username) VALUES ("yousef");', 'إدخال أول.'),
  ('SELECT * FROM accounts;', 'بنشوفه.'),
  ('INSERT OR IGNORE INTO accounts (username) VALUES ("yousef");', 'اسم مكرر: بيتجاهل.'),
  ('SELECT changes() AS مكرر_اتضاف;', 'صفر.'),
  ('SELECT COUNT(*) AS عدد FROM accounts;', 'حساب واحد بس.'),
 ],
}

W['sql_l17'] = {
 0: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('CREATE TABLE students (name TEXT, score INTEGER, city TEXT);', 'جدول طلاب.'),
  ('INSERT INTO students VALUES ("يوسف", 88, "القاهرة"), ("علي", 62, "الجيزة"), ("منى", 95, "القاهرة");', 'تلات طلاب.'),
  ('CREATE VIEW passed AS SELECT name, score, city FROM students WHERE score >= 75;', 'VIEW معناها عرض محفوظ: استعلام متخزن باسم، بتستخدمه كأنه جدول. مابيخزنش بيانات، بيخزن الاستعلام.'),
  ('SELECT * FROM passed;', 'بنقرا من العرض: الناجحين بس.'),
  ('SELECT COUNT(*) AS عدد_الناجحين FROM passed;', 'بنعد من العرض.'),
  ('SELECT city, COUNT(*) AS عدد FROM passed GROUP BY city;', 'بنعمل تجميع على العرض زي أي جدول.'),
 ],
 1: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('CREATE TABLE orders (customer TEXT, amount REAL);', 'جدول طلبات.'),
  ('INSERT INTO orders VALUES ("يوسف", 250), ("يوسف", 100), ("منى", 400);', 'تلات طلبات.'),
  ('CREATE VIEW customer_totals AS', 'عرض تقرير.'),
  ('SELECT customer, COUNT(*) AS orders_count, SUM(amount) AS total', 'بنختار العميل وعدد طلباته وإجماليها.'),
  ('FROM orders GROUP BY customer;', 'بنستخدم GROUP BY جوه العرض، فالتجميع محفوظ في تعريف العرض.'),
  ('SELECT * FROM customer_totals ORDER BY total DESC;', 'بنقرا التقرير مرتب.'),
  ('SELECT customer FROM customer_totals WHERE total > 200;', 'بنفلتر على عمود محسوب جوه العرض.'),
  ('SELECT name FROM sqlite_master WHERE type = "view";', 'بنشوف أسماء العروض الموجودة.'),
 ],
}

W['sql_l18'] = {
 0: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT);', 'جدول بسيط.'),
  ('INSERT INTO users (name) VALUES ("يوسف");', 'صف واحد.'),
  ('ALTER TABLE users ADD COLUMN email TEXT;', 'ALTER TABLE ADD COLUMN بتضيف عمود جديد لجدول موجود، والصفوف القديمة بتاخد NULL.'),
  ('UPDATE users SET email = "a@b.com" WHERE id = 1;', 'بنملا القيمة للصف القديم.'),
  ('SELECT * FROM users;', 'بنشوف النتيجة.'),
  ('.schema users', 'بنشوف تعريف الجدول بعد التعديل.'),
 ],
 1: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('CREATE TABLE items (id INTEGER PRIMARY KEY, title TEXT, old_col TEXT);', 'جدول فيه عمود باسم قديم.'),
  ('INSERT INTO items (title, old_col) VALUES ("كتاب", "x");', 'صف للتجربة.'),
  ('ALTER TABLE items RENAME COLUMN title TO name;', 'RENAME COLUMN بتغير اسم العمود من غير ما تفقد بياناته.'),
  ('SELECT * FROM items;', 'الاسم الجديد ظاهر.'),
  ('CREATE TABLE items_new (id INTEGER PRIMARY KEY, name TEXT);', 'بنعمل جدول جديد بالشكل المطلوب.'),
  ('INSERT INTO items_new (id, name) SELECT id, name FROM items;', 'بننسخ البيانات من القديم للجديد بأمر واحد: INSERT مع SELECT.'),
  ('DROP TABLE items;', 'DROP TABLE بتحذف الجدول القديم بالكامل.'),
  ('ALTER TABLE items_new RENAME TO products;', 'RENAME TO بتغير اسم الجدول نفسه. دي الطريقة المعتادة في SQLite لما تحتاج تغير نوع عمود.'),
  ('SELECT * FROM products;', 'بنقرا من الجدول الجديد.'),
 ],
}
