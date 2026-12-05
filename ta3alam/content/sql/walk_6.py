# -*- coding: utf-8 -*-
# شرح سطر بسطر لأمثلة كورس SQL — الدروس 19 إلى 22
W = {}

W['sql_l19'] = {
 0: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('CREATE TABLE accounts (id INTEGER PRIMARY KEY, name TEXT, balance REAL);', 'جدول حسابات برصيد.'),
  ('INSERT INTO accounts (name, balance) VALUES ("يوسف", 1000), ("منى", 500);', 'حسابين.'),
  ('BEGIN;', 'BEGIN بتبدأ معاملة: كل الأوامر اللي بعدها بتتحسب كوحدة واحدة.'),
  ('UPDATE accounts SET balance = balance - 200 WHERE id = 1;', 'بنخصم من الأول.'),
  ('UPDATE accounts SET balance = balance + 200 WHERE id = 2;', 'بنضيف للتاني. لو حصل خطأ بينهم، الاتنين بيتلغوا.'),
  ('COMMIT;', 'COMMIT بتثبت كل التغييرات نهائيًا.'),
  ('SELECT * FROM accounts;', 'التحويل تم: 800 و 700.'),
  ('BEGIN;', 'معاملة تانية للتجربة.'),
  ('UPDATE accounts SET balance = balance - 5000 WHERE id = 1;', 'مبلغ أكبر من الرصيد.'),
  ('ROLLBACK;', 'ROLLBACK بتلغي كل اللي في المعاملة وترجع للحالة السابقة.'),
  ('SELECT * FROM accounts;', 'الأرصدة زي ما كانت قبل المحاولة.'),
 ],
 1: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('CREATE TABLE accounts (id INTEGER PRIMARY KEY, name TEXT, balance REAL);', 'جدول حسابات.'),
  ('INSERT INTO accounts (name, balance) VALUES ("يوسف", 1000), ("منى", 500);', 'حسابين.'),
  ('BEGIN;', 'بداية المعاملة.'),
  ('UPDATE accounts SET balance = balance - 2000 WHERE id = 1 AND balance >= 2000;', 'الشرط في WHERE بيمنع الخصم لو الرصيد مش كافي: مفيش صف هيتعدل.'),
  ('SELECT changes() AS صفوف_اتعدلت;', 'changes() بتقول كام صف اتأثر: صفر معناها العملية ماتنفذتش. دي طريقة نعرف بيها إن العملية فشلت.'),
  ('ROLLBACK;', 'بنلغي المعاملة عشان نرجع للحالة الأصلية.'),
  ('SELECT name, balance FROM accounts;', 'الأرصدة الأصلية.'),
  ('BEGIN;', 'معاملة جديدة.'),
  ('UPDATE accounts SET balance = balance - 300 WHERE id = 1 AND balance >= 300;', 'خصم آمن بشرط.'),
  ('UPDATE accounts SET balance = balance + 300 WHERE id = 2;', 'إضافة للطرف التاني.'),
  ('COMMIT;', 'بنثبت.'),
  ('SELECT name, balance FROM accounts;', 'التحويل نجح: 700 و 800.'),
 ],
}

W['sql_l20'] = {
 0: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('CREATE TABLE students (name TEXT, score INTEGER);', 'جدول طلاب.'),
  ('INSERT INTO students VALUES ("يوسف", 88), ("علي", 62), ("منى", 95), ("سارة", 88);', 'أربع طلاب، وفيه درجتين متساويين.'),
  ('SELECT name, score, ROW_NUMBER() OVER (ORDER BY score DESC) AS رقم FROM students;', 'ROW_NUMBER بترقم الصفوف بالتسلسل من غير تكرار، و OVER بتحدد الترتيب. الدرجتين المتساويتين بياخدوا أرقام مختلفة.'),
  ('SELECT name, score, RANK() OVER (ORDER BY score DESC) AS رتبة, DENSE_RANK() OVER (ORDER BY score DESC) AS رتبة_متلاصقة FROM students;', 'RANK بتدي نفس الرقم للمتساويين وتقفز الرقم اللي بعده، و DENSE_RANK بتدي نفس الرقم من غير قفز.'),
 ],
 1: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('CREATE TABLE orders (customer TEXT, amount REAL, day TEXT);', 'جدول طلبات.'),
  ('INSERT INTO orders VALUES', 'بداية الصفوف.'),
  ('  ("يوسف", 250, "السبت"), ("يوسف", 100, "الأحد"), ("منى", 400, "السبت");', 'تلات طلبات.'),
  ('SELECT customer, day, amount, SUM(amount) OVER (PARTITION BY customer) AS مجموع_العميل FROM orders;', 'PARTITION BY بتقسم الصفوف لمجموعات، والجمع بيتحسب لكل مجموعة، مع إن كل صف بيفضل ظاهر.'),
  ('SELECT customer, day, amount, LAG(amount) OVER (PARTITION BY customer ORDER BY day) AS المبلغ_السابق FROM orders;', 'LAG بترجع قيمة الصف السابق في نفس المجموعة، ومفيدة جدًا في المقارنات الزمنية.'),
  ('SELECT customer, amount, ROUND(100.0 * amount / SUM(amount) OVER (), 1) AS نسبة_من_الإجمالي FROM orders;', 'OVER () من غير تقسيم معناها على كل الصفوف: بنحسب نسبة كل طلب من الإجمالي.'),
 ],
}

W['sql_l21'] = {
 0: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('CREATE TABLE orders (customer TEXT, amount REAL);', 'جدول طلبات.'),
  ('INSERT INTO orders VALUES ("يوسف", 250), ("يوسف", 100), ("منى", 400), ("علي", 150);', 'أربع طلبات.'),
  ('WITH totals AS (', 'WITH بتبدأ CTE: استعلام مؤقت باسم، بنستخدمه كأنه جدول. ده بيخلي الاستعلامات المعقدة مقروءة.'),
  ('    SELECT customer, SUM(amount) AS total', 'بنحسب إجمالي كل عميل.'),
  ('    FROM orders', 'من جدول الطلبات.'),
  ('    GROUP BY customer', 'بتجميع العميل.'),
  (')', 'قفلنا الـCTE.'),
  ('SELECT * FROM totals WHERE total > 200 ORDER BY total DESC;', 'بنستخدم النتيجة ونفلتر عليها.'),
 ],
 1: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('CREATE TABLE orders (customer TEXT, amount REAL);', 'جدول طلبات.'),
  ('INSERT INTO orders VALUES ("يوسف", 250), ("منى", 400);', 'طلبين.'),
  ('WITH totals AS (SELECT customer, SUM(amount) AS total FROM orders GROUP BY customer),', 'أول CTE، والفاصلة معناها إن فيه تاني.'),
  ('ranked AS (SELECT customer, total, RANK() OVER (ORDER BY total DESC) AS r FROM totals)', 'CTE تاني بيستخدم الأول، وفيه دالة نافذة للترتيب.'),
  ('SELECT * FROM ranked;', 'بنقرا النتيجة النهائية.'),
  ('WITH RECURSIVE nums(n) AS (', 'RECURSIVE معناها (الـCTE بيستخدم نفسه): مفيدة لتوليد سلاسل.'),
  ('    SELECT 1', 'الحالة الابتدائية.'),
  ('    UNION ALL', 'بنضم النتايج الجديدة للقديمة.'),
  ('    SELECT n + 1 FROM nums WHERE n < 5', 'بنزود واحد طول ما الرقم أقل من 5.'),
  (')', 'قفلنا الـCTE.'),
  ('SELECT n FROM nums;', 'النتيجة 1 لـ5.'),
 ],
}

W['sql_l22'] = {
 0: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('CREATE TABLE bad_orders (customer TEXT, customer_city TEXT, item TEXT, amount REAL);', 'جدول فيه تكرار: اسم العميل ومدينته متكررين في كل طلب. ده تكرار بيانات.'),
  ('INSERT INTO bad_orders VALUES', 'بداية الصفوف.'),
  ('  ("يوسف", "القاهرة", "كتاب", 100),', 'طلب أول.'),
  ('  ("يوسف", "القاهرة", "قلم", 20),', 'اسم ومدينة مكررين.'),
  ('  ("منى", "الجيزة", "كتاب", 100);', 'عميلة تانية.'),
  ('SELECT customer, COUNT(*) AS طلبات, COUNT(DISTINCT customer_city) AS مدن_مختلفة FROM bad_orders GROUP BY customer;', 'مدن_مختلفة = 1 معناها مفيش تعارض، لكن التكرار نفسه ممكن يسبب تعارض لو اتعدل في صف واحد بس.'),
  ('SELECT COUNT(*) AS صفوف, COUNT(DISTINCT customer) AS عملاء FROM bad_orders;', 'عدد الصفوف أكبر من عدد العملاء، وده مؤشر على التكرار.'),
 ],
 1: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT, city TEXT);', 'جدول عملاء: بيانات كل عميل في مكان واحد.'),
  ('CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER, item TEXT, amount REAL);', 'جدول طلبات بيربط بالعميل برقم، فمفيش تكرار للاسم والمدينة.'),
  ('INSERT INTO customers (name, city) VALUES ("يوسف", "القاهرة"), ("منى", "الجيزة");', 'عميلين.'),
  ('INSERT INTO orders (customer_id, item, amount) VALUES (1, "كتاب", 100), (1, "قلم", 20), (2, "كتاب", 100);', 'تلات طلبات بأرقام العملاء.'),
  ('SELECT c.name, c.city, COUNT(o.id) AS طلبات, SUM(o.amount) AS إجمالي', 'بنرجع نفس المعلومات اللي كانت في الجدول القديم.'),
  ('FROM customers c JOIN orders o ON o.customer_id = c.id', 'الربط بيرجع البيانات من غير تكرار.'),
  ('GROUP BY c.id;', 'تجميع بالمعرّف، وده الأدق لأن الاسم ممكن يتكرر.'),
  ('SELECT COUNT(*) AS صفوف_العملاء FROM customers;', 'عدد العملاء الحقيقي، مش عدد الطلبات.'),
 ],
}
