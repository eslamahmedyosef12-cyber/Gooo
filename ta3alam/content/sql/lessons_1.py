# -*- coding: utf-8 -*-
import sys,os
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from _common import mk,q
def C(*lines): return '\n'.join(lines)
L={}

L['sql_l1']=mk('أول استعلام SELECT',
 'SQL لغة الكلام مع قواعد البيانات. أول أمر بتتعلمه هو SELECT اللي بيقرأ البيانات.',
 'SELECT * FROM table بيجيب كل الأعمدة. SELECT name, price بيجيب أعمدة محددة. AS لإعطاء اسم للعمود. السطر بينتهي بـ;. النص بين علامات \' \'. الأرقام بدون علامات. الأوامر الكبيرة مش حساسة لحالة الحروف.',
 [('SELECT','اختر بيانات.'),('FROM','من جدول.'),('AS','اسم بديل.'),(';','نهاية الأمر.'),('table','جدول.')],
 ['اعمل جدول.','اقرأ كل الأعمدة.','اقرأ عمودين.','استخدم AS.'],
 [('جدول وأول قراءة',C('CREATE TABLE students (name TEXT, score INTEGER);','INSERT INTO students VALUES ("يوسف", 88), ("علي", 62), ("منى", 95);','','SELECT * FROM students;')),
  ('اختيار أعمدة',C('.headers on','CREATE TABLE books (title TEXT, price REAL, pages INTEGER);','INSERT INTO books VALUES ("تعلم SQL", 150.5, 320), ("قواعد البيانات", 200, 450);','','SELECT title, price FROM books;','','SELECT title AS "اسم الكتاب", price AS "السعر" FROM books;'))],
 [('نسيان ;','الأمر مش هيتنفذ.'),
  ('استخدام علامات تنصيص مزدوجة للنص','في SQL القياسي النص بـ\' \'.')],
 'اعمل جدول موظفين واقرأ الاسم والراتب.',
 'CREATE TABLE employees (name TEXT, salary REAL);\n-- اكتب هنا',
 C('CREATE TABLE employees (name TEXT, salary REAL);','INSERT INTO employees VALUES ("يوسف", 5000), ("منى", 7000);','SELECT name, salary FROM employees;'),
 [q('القراءة بـ؟',['SELECT','GET','READ','FETCH'],0,'SELECT.'),q('من جدول بـ؟',['FROM','IN','AT','ON'],0,'FROM.'),q('اسم بديل للعمود بـ؟',['AS','ALIAS','NAME','RENAME'],0,'AS.'),q('نهاية الأمر بـ؟',[';','.',':',','],0,';.')],
 ['SELECT/FROM أساس.','AS للاسم البديل.','; لنهاية الأمر.'],
 'اعمل جدول درجات واقرأ الأسماء فقط.',['يستخدم SELECT.','يحدد الأعمدة.','ينهي الأمر بـ;.'],20)
