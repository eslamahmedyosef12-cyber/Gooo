# -*- coding: utf-8 -*-
# شرح سطر بسطر لأمثلة كورس SQL — الدروس 11 إلى 14
W = {}

W['sql_l11'] = {
 0: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT);', 'جدول عملاء.'),
  ('CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER, amount REAL);', 'جدول طلبات، و customer_id بيربط بالعميل.'),
  ('INSERT INTO customers VALUES (1, "يوسف"), (2, "منى"), (3, "علي");', 'تلات عملاء.'),
  ('INSERT INTO orders VALUES (1, 1, 250), (2, 2, 400);', 'طلبين بس، فعلي معندوش طلبات.'),
  ('SELECT c.name, o.amount FROM customers c LEFT JOIN orders o ON c.id = o.customer_id;', 'LEFT JOIN بيرجع كل صفوف الجدول الشمال (العملاء) حتى لو مفيش طلبات، وبيحط NULL في مكان الطلب.'),
  ('SELECT c.name, o.amount FROM customers c JOIN orders o ON c.id = o.customer_id;', 'JOIN العادي بيرجع الصفوف اللي ليها طلب بس، فعلي بيختفي. ده الفرق الأساسي.'),
 ],
 1: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT);', 'جدول عملاء.'),
  ('CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER, amount REAL);', 'جدول طلبات.'),
  ('INSERT INTO customers VALUES (1, "يوسف"), (2, "منى"), (3, "علي");', 'تلات عملاء.'),
  ('INSERT INTO orders VALUES (1, 1, 250), (2, 2, 400);', 'طلبين.'),
  ('SELECT c.name FROM customers c LEFT JOIN orders o ON c.id = o.customer_id WHERE o.id IS NULL;', 'الشرط ده بيختار الصفوف اللي مفيش لها طلب: النتيجة علي بس.'),
  ('SELECT c.name, COUNT(o.id) AS عدد_الطلبات FROM customers c LEFT JOIN orders o ON c.id = o.customer_id GROUP BY c.name;', 'COUNT(o.id) بتعد الطلبات وبتدي صفر لعلي، لأن COUNT بتتجاهل NULL. لو استخدمت COUNT(*) كان هيدي 1 غلط.'),
 ],
}

W['sql_l12'] = {
 0: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('CREATE TABLE students (name TEXT, score INTEGER);', 'جدول طلاب.'),
  ('CREATE TABLE teachers (name TEXT);', 'جدول مدرسين.'),
  ('INSERT INTO students VALUES ("يوسف", 88), ("منى", 95);', 'طالبين.'),
  ('INSERT INTO teachers VALUES ("أحمد"), ("يوسف");', 'مدرسين، ويوسف موجود في الاتنين.'),
  ('SELECT name FROM students UNION SELECT name FROM teachers;', 'UNION بيجمع نتايج استعلامين ويشيل التكرار، فيوسف هيظهر مرة واحدة.'),
  ('SELECT name FROM students UNION ALL SELECT name FROM teachers;', 'UNION ALL بيحتفظ بالتكرار، فيوسف هيظهر مرتين.'),
 ],
 1: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('CREATE TABLE products (name TEXT, price REAL);', 'جدول منتجات.'),
  ('INSERT INTO products VALUES ("كيبورد", 250), ("ماوس", 80), ("شاشة", 1800), ("قلم", 10);', 'أربع منتجات.'),
  ('SELECT name, price FROM products WHERE price > (SELECT AVG(price) FROM products);', 'الاستعلام اللي جوه الأقواس بيتنفذ الأول ويرجع المتوسط، وبعدين بنقارن بيه. ده اسمه استعلام فرعي.'),
  ('SELECT name FROM products WHERE price = (SELECT MAX(price) FROM products);', 'أغلى منتج عن طريق استعلام فرعي بيرجع أعلى سعر.'),
  ('SELECT name, price FROM (SELECT name, price FROM products ORDER BY price DESC LIMIT 2);', 'استعلام فرعي في مكان الجدول: أغلى منتجين.'),
 ],
}

W['sql_l13'] = {
 0: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('CREATE TABLE IF NOT EXISTS students (', 'IF NOT EXISTS معناها (اعمل الجدول بس لو مش موجود)، فالأمر مابيفشلش لو اتنفذ مرتين.'),
  ('    id INTEGER PRIMARY KEY,', 'المفتاح الأساسي.'),
  ('    name TEXT NOT NULL,', 'NOT NULL معناها (ممنوع يكون فاضي).'),
  ('    score INTEGER DEFAULT 0,', 'DEFAULT 0 معناها (لو مبعتتش قيمة استخدم صفر).'),
  ('    city TEXT', 'عمود ممكن يكون فاضي.'),
  (');', 'قفلنا تعريف الجدول.'),
  ('INSERT INTO students (name, score, city) VALUES ("يوسف", 88, "القاهرة");', 'بنحدد الأعمدة، فالمفتاح بيتولد لوحده.'),
  ('SELECT * FROM students;', 'بنشوف البيانات.'),
  ('.schema students', 'أمر أداة sqlite3 بيعرض تعريف الجدول اللي اتعمل فعلاً.'),
 ],
 1: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('CREATE TABLE products (', 'تعريف جدول منتجات.'),
  ('    id INTEGER PRIMARY KEY,', 'المفتاح.'),
  ('    name TEXT NOT NULL,', 'الاسم إجباري.'),
  ('    price REAL NOT NULL,', 'السعر إجباري ورقم عشري.'),
  ('    created_at TEXT DEFAULT CURRENT_TIMESTAMP', 'CURRENT_TIMESTAMP بتتحط تلقائيًا وقت الإدخال.'),
  (');', 'قفلنا الجدول.'),
  ('INSERT INTO products (name, price) VALUES ("كيبورد", 250);', 'بنضيف من غير التاريخ، فهو بيتحط لوحده.'),
  ('INSERT INTO products (name, price) VALUES ("ماوس", 80.5);', 'منتج بسعر عشري.'),
  ('SELECT * FROM products;', 'بنشوف البيانات.'),
  ('SELECT name, typeof(price) AS نوع_السعر FROM products;', 'typeof بتقول نوع القيمة المخزنة فعلاً. SQLite مرنة في الأنواع، وده الفرق بينها وبين قواعد البيانات الصارمة.'),
 ],
}

W['sql_l14'] = {
 0: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('PRAGMA foreign_keys = ON;', 'PRAGMA بتشغل خصائص في SQLite. تشغيل المفاتيح الأجنبية لازم يتعمل في كل اتصال، وإلا مش هيتم فرض القيد.'),
  ('CREATE TABLE customers (', 'جدول العملاء.'),
  ('    id INTEGER PRIMARY KEY,', 'المفتاح الأساسي.'),
  ('    name TEXT NOT NULL', 'الاسم إجباري.'),
  (');', 'قفلنا الجدول.'),
  ('CREATE TABLE orders (', 'جدول الطلبات.'),
  ('    id INTEGER PRIMARY KEY,', 'المفتاح.'),
  ('    customer_id INTEGER NOT NULL,', 'رقم العميل إجباري.'),
  ('    amount REAL NOT NULL,', 'المبلغ إجباري.'),
  ('    FOREIGN KEY (customer_id) REFERENCES customers(id)', 'FOREIGN KEY معناها (القيمة دي لازم تكون موجودة في جدول العملاء). ده بيمنع طلب لعميل مش موجود.'),
  (');', 'قفلنا الجدول.'),
  ('INSERT INTO customers (name) VALUES ("يوسف");', 'عميل واحد برقم 1.'),
  ('INSERT INTO orders (customer_id, amount) VALUES (1, 250);', 'طلب للعميل ده.'),
  ('SELECT * FROM orders;', 'بنشوف الطلبات.'),
  ('PRAGMA foreign_key_check;', 'بيفحص هل فيه صفوف بتخالف القيد. النتيجة فاضية معناها كله سليم.'),
  ('SELECT o.id, o.customer_id FROM orders o LEFT JOIN customers c ON c.id = o.customer_id WHERE c.id IS NULL;', 'طريقة يدوية لاكتشاف الطلبات اليتيمة.'),
 ],
 1: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('PRAGMA foreign_keys = ON;', 'تشغيل القيود.'),
  ('CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT);', 'جدول عملاء.'),
  ('CREATE TABLE orders (', 'جدول طلبات.'),
  ('    id INTEGER PRIMARY KEY,', 'المفتاح.'),
  ('    customer_id INTEGER,', 'رقم العميل.'),
  ('    amount REAL,', 'المبلغ.'),
  ('    FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE CASCADE', 'ON DELETE CASCADE معناها (لو العميل اتحذف، احذف طلباته معاه تلقائيًا).'),
  (');', 'قفلنا الجدول.'),
  ('INSERT INTO customers (name) VALUES ("يوسف"), ("منى");', 'عميلين.'),
  ('INSERT INTO orders (customer_id, amount) VALUES (1, 250), (1, 100), (2, 400);', 'طلبين للأول وطلب للتانية.'),
  ('SELECT COUNT(*) AS قبل_الحذف FROM orders;', 'العدد 3.'),
  ('DELETE FROM customers WHERE id = 1;', 'حذف العميل الأول.'),
  ('SELECT COUNT(*) AS بعد_الحذف FROM orders;', 'بقى 1 بس، لأن طلباته اتحذفت معاه.'),
 ],
}
