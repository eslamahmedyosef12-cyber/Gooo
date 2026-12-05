# -*- coding: utf-8 -*-
# شرح سطر بسطر لأمثلة كورس SQL — الدروس 23 و24
W = {}

W['sql_l23'] = {
 0: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT, city TEXT);', 'جدول مستخدمين.'),
  ('INSERT INTO users (email, city) VALUES ("a@b.com", "القاهرة"), ("c@d.com", "الجيزة"), ("e@f.com", "القاهرة");', 'تلات صفوف.'),
  ('EXPLAIN QUERY PLAN SELECT * FROM users WHERE city = "القاهرة";', 'قبل الفهرس: الخطة هتقول SCAN، يعني SQLite هتقرا كل الصفوف. ده مقبول في جدول صغير وبطيء جدًا في جدول كبير.'),
  ('CREATE INDEX idx_city ON users(city);', 'بنعمل فهرس على العمود اللي بنبحث بيه كتير.'),
  ('EXPLAIN QUERY PLAN SELECT * FROM users WHERE city = "القاهرة";', 'بعد الفهرس: الخطة بتتغير لاستخدام الفهرس (SEARCH)، فالبحث بيبقى أسرع بكتير.'),
 ],
 1: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('CREATE TABLE orders (id INTEGER PRIMARY KEY, customer TEXT, amount REAL);', 'جدول طلبات.'),
  ('INSERT INTO orders (customer, amount) VALUES ("يوسف", 250), ("منى", 400);', 'طلبين.'),
  ('CREATE INDEX idx_customer ON orders(customer);', 'فهرس على العميل، مفيد لأننا بنجمع بيه.'),
  ('EXPLAIN QUERY PLAN SELECT customer, SUM(amount) FROM orders GROUP BY customer;', 'بنشوف هل التجميع بيستخدم الفهرس ولا لأ.'),
  ('SELECT customer, SUM(amount) AS total FROM orders GROUP BY customer ORDER BY total DESC LIMIT 1;', 'أعلى عميل بإجمالي، والـLIMIT 1 بيوفر شغل بعد الترتيب.'),
 ],
}

W['sql_l24'] = {
 0: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('PRAGMA foreign_keys = ON;', 'تشغيل فرض المفاتيح الأجنبية.'),
  ('CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT NOT NULL, city TEXT);', 'جدول العملاء.'),
  ('CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT NOT NULL, price REAL CHECK (price > 0));', 'جدول منتجات، والسعر لازم يكون موجب.'),
  ('CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL, created_at TEXT, FOREIGN KEY (customer_id) REFERENCES customers(id));', 'جدول الطلبات، وكل طلب لازم يكون لعميل موجود.'),
  ('CREATE TABLE order_items (order_id INTEGER, product_id INTEGER, qty INTEGER, FOREIGN KEY (order_id) REFERENCES orders(id), FOREIGN KEY (product_id) REFERENCES products(id));', 'جدول بنود الطلب: بيربط الطلب بالمنتج، وفيه عمودين مفاتيح أجنبية.'),
  ('INSERT INTO customers (name, city) VALUES ("يوسف", "القاهرة"), ("منى", "الجيزة"), ("علي", "القاهرة");', 'تلات عملاء.'),
  ('INSERT INTO products (name, price) VALUES ("كيبورد", 250), ("ماوس", 80), ("شاشة", 1800);', 'تلات منتجات.'),
  ('INSERT INTO orders (customer_id, created_at) VALUES (1, "2026-12-01"), (1, "2026-12-03"), (2, "2026-12-02");', 'تلات طلبات: اتنين ليوسف وواحد لمنى.'),
  ('INSERT INTO order_items VALUES (1, 1, 2), (1, 2, 1), (2, 3, 1), (3, 2, 3);', 'بنود: كميات المنتجات في كل طلب.'),
  ('CREATE INDEX idx_items_order ON order_items(order_id);', 'فهرس على رقم الطلب، لأن كل التقارير هتربط بيه.'),
  ('SELECT COUNT(*) AS عملاء FROM customers;', 'عدد العملاء.'),
  ('SELECT COUNT(*) AS طلبات FROM orders;', 'عدد الطلبات.'),
  ('SELECT COUNT(*) AS بنود FROM order_items;', 'عدد البنود.'),
 ],
 1: [
  ('.headers on', 'إظهار الأعمدة.'),
  ('CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT);', 'جدول عملاء.'),
  ('CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT, price REAL);', 'جدول منتجات.'),
  ('CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER);', 'جدول طلبات.'),
  ('CREATE TABLE order_items (order_id INTEGER, product_id INTEGER, qty INTEGER);', 'جدول بنود.'),
  ('INSERT INTO customers (name) VALUES ("يوسف"), ("منى");', 'عميلين.'),
  ('INSERT INTO products (name, price) VALUES ("كيبورد", 250), ("ماوس", 80), ("شاشة", 1800);', 'منتجات.'),
  ('INSERT INTO orders (customer_id) VALUES (1), (1), (2);', 'تلات طلبات.'),
  ('INSERT INTO order_items VALUES (1, 1, 2), (1, 2, 1), (2, 3, 1), (3, 2, 3);', 'بنود الطلبات.'),
  ('SELECT c.name, SUM(oi.qty * p.price) AS إجمالي', 'تقرير إجمالي كل عميل: بنضرب الكمية في السعر.'),
  ('FROM customers c', 'من العملاء.'),
  ('JOIN orders o ON o.customer_id = c.id', 'ربط بالطلبات.'),
  ('JOIN order_items oi ON oi.order_id = o.id', 'ربط بالبنود.'),
  ('JOIN products p ON p.id = oi.product_id', 'ربط بالمنتجات عشان نجيب السعر.'),
  ('GROUP BY c.id ORDER BY إجمالي DESC;', 'تجميع بالعميل وترتيب من الأعلى.'),
  ('SELECT p.name, SUM(oi.qty) AS كمية FROM products p JOIN order_items oi ON oi.product_id = p.id GROUP BY p.id ORDER BY كمية DESC;', 'تقرير الكميات المباعة لكل منتج.'),
  ('SELECT ROUND(AVG(total), 2) AS متوسط_الطلب FROM (SELECT o.id, SUM(oi.qty * p.price) AS total FROM orders o JOIN order_items oi ON oi.order_id = o.id JOIN products p ON p.id = oi.product_id GROUP BY o.id);', 'متوسط قيمة الطلب: استعلام فرعي بيحسب إجمالي كل طلب، والاستعلام الكبير بياخد المتوسط.'),
  ('SELECT c.name, RANK() OVER (ORDER BY SUM(oi.qty * p.price) DESC) AS رتبة FROM customers c JOIN orders o ON o.customer_id = c.id JOIN order_items oi ON oi.order_id = o.id JOIN products p ON p.id = oi.product_id GROUP BY c.id;', 'ترتيب العملاء بإجمالي مشترياتهم باستخدام دالة نافذة.'),
 ],
}
