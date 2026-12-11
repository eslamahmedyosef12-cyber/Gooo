# -*- coding: utf-8 -*-
import sys,os
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from _common import mk,q
def C(*lines): return '\n'.join(lines)
L={}

L['php_l19']=mk('قواعد البيانات بـPDO',
 'أي تطبيق ويب حقيقي بيخزن بياناته في قاعدة بيانات. PHP بتتكلم مع MySQL وSQLite عن طريق PDO.',
 'new PDO("sqlite::memory:") للاتصال. exec للتنفيذ المباشر، query للقراءة، prepare وexecute للاستعلامات الآمنة. fetch وfetchAll لقراءة الصفوف، وfetchColumn لقيمة واحدة. PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION بيخلي الأخطاء استثناءات.',
 [('PDO','واجهة قواعد البيانات.'),('exec','تنفيذ أمر.'),('query','استعلام.'),('fetchAll','كل الصفوف.'),('DSN','وصف الاتصال.'),('SQL','لغة القواعد.')],
 ['اتصل بقاعدة.','اعمل جدول.','أدخل بيانات.','اقرأ واطبع.'],
 [('اتصال وجدول',C('<?php','$pdo = new PDO("sqlite::memory:");','$pdo->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);','','$pdo->exec("CREATE TABLE lessons (id INTEGER PRIMARY KEY, title TEXT, minutes INTEGER)");','$pdo->exec("INSERT INTO lessons (title, minutes) VALUES (\\"المتغيرات\\", 25)");','$pdo->exec("INSERT INTO lessons (title, minutes) VALUES (\\"الدوال\\", 30)");','','$rows = $pdo->query("SELECT * FROM lessons")->fetchAll(PDO::FETCH_ASSOC);','echo "عدد الدروس: ", count($rows), "\\n";','','foreach ($rows as $r) {','    echo $r["id"], ". ", $r["title"], " (", $r["minutes"], " د)\\n";','}','','$total = $pdo->query("SELECT SUM(minutes) FROM lessons")->fetchColumn();','echo "إجمالي الدقائق: $total\\n";')),
  ('استعلامات مجهزة',C('<?php','$pdo = new PDO("sqlite::memory:");','$pdo->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);','$pdo->exec("CREATE TABLE students (id INTEGER PRIMARY KEY, name TEXT, score INTEGER)");','','$insert = $pdo->prepare("INSERT INTO students (name, score) VALUES (?, ?)");','foreach ([["يوسف", 88], ["علي", 62], ["منى", 95]] as $s) {','    $insert->execute($s);','}','','$find = $pdo->prepare("SELECT * FROM students WHERE score >= ? ORDER BY score DESC");','$find->execute([75]);','foreach ($find->fetchAll(PDO::FETCH_ASSOC) as $r) {','    echo $r["name"], ": ", $r["score"], "\\n";','}','','$avg = $pdo->query("SELECT AVG(score) FROM students")->fetchColumn();','echo "المتوسط: ", round($avg, 1), "\\n";','','$count = $pdo->query("SELECT COUNT(*) FROM students")->fetchColumn();','echo "العدد: $count\\n";'))],
 [('تجميع الاستعلام بـ" . $var','ده فتح لباب SQL Injection. استخدم prepare مع ?.'),
  ('نسيان ERRMODE_EXCEPTION','الأخطاء بتفشل بصمت.')],
 'اعمل جدول درجات وأدخل 3 صفوف واطبع أعلى درجة.',
 '<?php\n// اكتب هنا',
 C('<?php','$pdo = new PDO("sqlite::memory:");','$pdo->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);','$pdo->exec("CREATE TABLE scores (name TEXT, score INTEGER)");','$st = $pdo->prepare("INSERT INTO scores (name, score) VALUES (?, ?)");','foreach ([["يوسف", 88], ["علي", 62], ["منى", 95]] as $s) $st->execute($s);','$top = $pdo->query("SELECT name, score FROM scores ORDER BY score DESC LIMIT 1")->fetch(PDO::FETCH_ASSOC);','echo "أعلى درجة: ", $top["name"], " - ", $top["score"], "\\n";'),
 [q('الاتصال بقاعدة بـ؟',['new PDO','new MySQL','connect','db'],0,'new PDO.'),q('القراءة بـ؟',['query','exec','run','select'],0,'query.'),q('كل الصفوف بـ؟',['fetchAll','fetch','getAll','rows'],0,'fetchAll.'),q('قيمة واحدة بـ؟',['fetchColumn','fetchOne','value','get'],0,'fetchColumn.')],
 ['PDO للاتصال.','query للقراءة.','prepare للكتابة الآمنة.'],
 'اعمل جدول منتجات وأدخل بيانات واطبع مجموع الأسعار.',['يستخدم PDO.','يستخدم prepare.','يطبع الإجمالي.'],35)

L['php_l20']=mk('الاستعلامات الآمنة',
 'لو دخل المستخدم كود SQL في الفورم، موقعك بيتهدد. الاستعلامات المجهزة هي الحل الأساسي.',
 'prepare("... WHERE name = ?") وexecute([$name]). الاسم ? بيربط قيمة مش كود. تقدر تستخدم :name بدل ?. PDO::quote بديل ضعيف. دائمًا اتعامل مع أي مدخل مستخدم كأنه خطر، وتحقق من النوع والطول كمان.',
 [('prepared statement','استعلام مجهز.'),('placeholder','مكان القيمة.'),('SQL injection','حقن SQL.'),('bindValue','ربط قيمة.'),('validation','تحقق.')],
 ['جرب حقن.','استخدم prepare.','اربط قيمة.','اطبع النتيجة.'],
 [('حقن مقابل آمن',C('<?php','$pdo = new PDO("sqlite::memory:");','$pdo->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);','$pdo->exec("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, role TEXT)");','$pdo->exec("INSERT INTO users (name, role) VALUES (\\"يوسف\\", \\"admin\\"), (\\"علي\\", \\"user\\")");','','$input = "admin\\" OR \\"1\\"=\\"1";','','$unsafe = "SELECT * FROM users WHERE role = \\"$input\\"";','echo "الاستعلام الخطر: $unsafe\\n";','','$safe = $pdo->prepare("SELECT * FROM users WHERE role = ?");','$safe->execute([$input]);','echo "الصفوف بالاستعلام الآمن: ", count($safe->fetchAll()), "\\n";','','$ok = $pdo->prepare("SELECT * FROM users WHERE role = ?");','$ok->execute(["admin"]);','foreach ($ok->fetchAll(PDO::FETCH_ASSOC) as $r) {','    echo "أدمن: ", $r["name"], "\\n";','}')),
  ('ربط بالاسم والتحقق',C('<?php','$pdo = new PDO("sqlite::memory:");','$pdo->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);','$pdo->exec("CREATE TABLE books (title TEXT, price REAL)");','','function addBook(PDO $pdo, string $title, float $price): void {','    if ($title === "" || $price < 0) {','        throw new InvalidArgumentException("بيانات غلط");','    }','    $st = $pdo->prepare("INSERT INTO books (title, price) VALUES (:title, :price)");','    $st->bindValue(":title", $title);','    $st->bindValue(":price", $price);','    $st->execute();','}','','addBook($pdo, "كتاب PHP", 150);','addBook($pdo, "كتاب SQL", 200);','try {','    addBook($pdo, "", 100);','} catch (InvalidArgumentException $e) {','    echo "مرفوض: ", $e->getMessage(), "\\n";','}','','echo "عدد الكتب: ", $pdo->query("SELECT COUNT(*) FROM books")->fetchColumn(), "\\n";','echo "المجموع: ", $pdo->query("SELECT SUM(price) FROM books")->fetchColumn(), "\\n";'))],
 [('بناء الاستعلام بالنص','$pdo->query("... WHERE id = $id") خطر. استخدم ?.'),
  ('الاعتماد على addslashes','مش كافي. استعلامات مجهزة فقط.')],
 'اكتب دالة بتبحث عن مستخدم بالاسم باستخدام استعلام مجهز.',
 '<?php\n// اكتب هنا',
 C('<?php','$pdo = new PDO("sqlite::memory:");','$pdo->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);','$pdo->exec("CREATE TABLE users (name TEXT)");','$pdo->exec("INSERT INTO users (name) VALUES (\\"يوسف\\"), (\\"منى\\")");','','function findUser(PDO $pdo, string $name): ?array {','    $st = $pdo->prepare("SELECT * FROM users WHERE name = ?");','    $st->execute([$name]);','    $row = $st->fetch(PDO::FETCH_ASSOC);','    return $row === false ? null : $row;','}','','echo var_export(findUser($pdo, "يوسف") !== null, true), "\\n";','echo var_export(findUser($pdo, "مش موجود") !== null, true), "\\n";'),
 [q('الاستعلام الآمن بـ؟',['prepare + execute','query + نص','exec + نص','PDO::quote فقط'],0,'prepare + execute.'),q('علامة القيمة بـ؟',['?','%s','{v}','$1'],0,'?.'),q('SQL Injection بتتعالج بـ؟',['الاستعلامات المجهزة','التحقق فقط','التشفير','الكوكيز'],0,'الاستعلامات المجهزة.'),q('ربط قيمة بالاسم بـ؟',['bindValue','bind','set','attach'],0,'bindValue.')],
 ['prepare يحمي من الحقن.','bindValue للربط.','التحقق من النوع كمان.'],
 'اكتب دالة إضافة كتاب بتحقق من البيانات واستعلام مجهز.',['يستخدم prepare.','يتحقق من المدخلات.','يطبع النتيجة.'],30)

L['php_l21']=mk('الفورمات والتحقق',
 'المستخدم بيدخل بيانات في فورم، وPHP بتستقبلها في $_POST و$_GET. أي بيانات داخلة لازم تتحقق منها.',
 '$_POST["name"] و$_GET["id"]. isset وempty للتحقق من الوجود. filter_var للتحقق من الإيميل. htmlspecialchars قبل العرض لمنع XSS. trim وتنظيف المسافات. رسائل خطأ واضحة للمستخدم وإعادة تعبئة الفورم.',
 [('$_POST','بيانات الفورم.'),('$_GET','بيانات الرابط.'),('isset','هل موجود.'),('filter_var','تحقق بنمط.'),('XSS','حقن سكربت.'),('htmlspecialchars','تأمين العرض.')],
 ['استقبل بيانات.','تحقق منها.','اجمع الأخطاء.','أمن العرض.'],
 [('تحقق من فورم',C('<?php','$input = ["name" => "  يوسف ", "email" => "yousef@site.com", "age" => "19"];','$errors = [];','','$name = trim($input["name"] ?? "");','$email = trim($input["email"] ?? "");','$age = $input["age"] ?? "";','','if ($name === "") {','    $errors[] = "الاسم مطلوب";','}','if (!filter_var($email, FILTER_VALIDATE_EMAIL)) {','    $errors[] = "الإيميل مش صحيح";','}','if (!ctype_digit((string)$age) || (int)$age < 10) {','    $errors[] = "العمر لازم رقم أكبر من 10";','}','','if ($errors) {','    foreach ($errors as $e) echo "- $e\\n";','} else {','    echo "تم التسجيل: $name ($email) عمره $age\\n";','}')),
  ('تأمين العرض',C('<?php','$comments = ["نص عادي", "<script>alert(1)</script>", "5 > 3"];','','foreach ($comments as $c) {','    echo "خطر: ", $c, "\\n";','    echo "آمن: ", htmlspecialchars($c, ENT_QUOTES, "UTF-8"), "\\n";','    echo "بدون وسوم: ", strip_tags($c), "\\n";','    echo "---\\n";','}','','$get = ["id" => "42", "page" => "abc"];','$id = filter_var($get["id"] ?? "", FILTER_VALIDATE_INT);','var_dump($id);','$page = filter_var($get["page"] ?? "", FILTER_VALIDATE_INT);','var_dump($page);','','echo isset($get["id"]) ? "id موجود\\n" : "id مش موجود\\n";','echo empty($get["missing"]) ? "missing فاضي\\n" : "";'))],
 [('عرض المدخلات مباشرة','ده XSS. استخدم htmlspecialchars.'),
  ('الاعتماد على JavaScript للتحقق','المستخدم يقدر يتخطاه. تحقق في PHP دائمًا.')],
 'اكتب تحقق لفورم تسجيل: اسم وإيميل وباسورد (8 حروف على الأقل) واطبع الأخطاء.',
 '<?php\n// اكتب هنا',
 C('<?php','$input = ["name" => "يوسف", "email" => "غلط", "password" => "123"];','$errors = [];','','if (trim($input["name"]) === "") $errors[] = "الاسم مطلوب";','if (!filter_var($input["email"], FILTER_VALIDATE_EMAIL)) $errors[] = "الإيميل غلط";','if (strlen($input["password"]) < 8) $errors[] = "الباسورد قصير";','','if ($errors) {','    foreach ($errors as $e) echo "- $e\\n";','} else {','    echo "تم التسجيل\\n";','}'),
 [q('بيانات الفورم في؟',['$_POST','$_GET','$_SESSION','$_COOKIE'],0,'$_POST.'),q('تأمين العرض بـ؟',['htmlspecialchars','strip_tags فقط','addslashes','intval'],0,'htmlspecialchars.'),q('التحقق من إيميل بـ؟',['filter_var','is_email','preg_match only','check'],0,'filter_var.'),q('التأكد إن متغير موجود بـ؟',['isset','empty','defined','exists'],0,'isset.')],
 ['$_POST للمدخلات.','filter_var للتحقق.','htmlspecialchars للعرض.'],
 'اكتب فورم تسجيل بتحقق كامل واطبع رسائل الخطأ.',['يستخدم isset.','يتحقق من كل حقل.','يطبع الأخطاء.'],30)
