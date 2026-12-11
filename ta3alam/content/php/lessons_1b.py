# -*- coding: utf-8 -*-
import sys,os
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from _common import mk,q
def C(*lines): return '\n'.join(lines)
L={}

L['php_l4']=mk('المصفوفات',
 'المصفوفة في PHP بتخزن قيم كتير، وهي أساس أي بيانات في الويب: قائمة منتجات، بيانات مستخدم، نتيجة استعلام.',
 'مصفوفة مفهرسة: $a = [1,2,3]. مصفوفة بمفاتيح: $user = ["name" => "يوسف"]. الدوال: count وarray_push وin_array وarray_keys وsort. اللف بـforeach ($a as $v) أو foreach ($a as $k => $v). المصفوفات في PHP مرتبطة (map) فعليًا.',
 [('array','مصفوفة.'),('count','عدد العناصر.'),('foreach','لف على العناصر.'),('=>','مفتاح لقيمة.'),('in_array','هل القيمة موجودة.')],
 ['اعمل مصفوفة.','اطبع العدد.','ضيف عنصر.','الف بـforeach.'],
 [('مصفوفة مفهرسة',C('<?php','$lessons = ["المتغيرات", "الشروط", "الحلقات", "الدوال"];','','echo "العدد: ", count($lessons), "\\n";','echo "الأول: ", $lessons[0], "\\n";','echo "الأخير: ", $lessons[count($lessons) - 1], "\\n";','','$lessons[] = "المصفوفات";','array_push($lessons, "الدوال المتقدمة");','','foreach ($lessons as $i => $l) {','    echo ($i + 1), ". $l\\n";','}','','echo "فيها الشروط؟ ", in_array("الشروط", $lessons) ? "أيوه" : "لأ", "\\n";')),
  ('مصفوفة بمفاتيح',C('<?php','$user = [','    "name" => "يوسف",','    "age" => 19,','    "skills" => ["PHP", "MySQL"],','];','','echo "الاسم: ", $user["name"], "\\n";','echo "العمر: ", $user["age"], "\\n";','echo "المهارات: ", implode(", ", $user["skills"]), "\\n";','','$user["city"] = "القاهرة";','foreach ($user as $key => $value) {','    if (is_array($value)) {','        $value = implode(", ", $value);','    }','    echo "$key = $value\\n";','}','','echo "المفاتيح: ", implode(", ", array_keys($user)), "\\n";'))],
 [('الوصول لمفتاح غير موجود','بيطلع Warning ويرجع null. استخدم ?? أو isset.'),
  ('نسيان أن المصفوفة بتبدأ من 0','العنصر الأول [$a[0]].')],
 'اعمل مصفوفة درجات، اطبع أعلاها وأقلها والمتوسط.',
 '<?php\n// اكتب هنا',
 C('<?php','$scores = [88, 62, 95, 74];','echo "العدد: ", count($scores), "\\n";','echo "أعلى: ", max($scores), "\\n";','echo "أقل: ", min($scores), "\\n";','echo "المتوسط: ", array_sum($scores) / count($scores), "\\n";','sort($scores);','echo "مرتبة: ", implode(", ", $scores), "\\n";'),
 [q('عدد العناصر بـ؟',['count','length','size','total'],0,'count.'),q('اللف على مصفوفة بـ؟',['foreach','for only','loop','each'],0,'foreach.'),q('المفتاح لقيمة بـ؟',['=>','->',':','='],0,'=>.'),q('هل القيمة موجودة بـ؟',['in_array','contains','has','find'],0,'in_array.')],
 ['count للعدد.','foreach للف.','=> للمفاتيح.'],
 'اعمل مصفوفة منتجات (اسم وسعر) واطبع الإجمالي وأغلى منتج.',['يستخدم مصفوفة متعددة.','يستخدم foreach.','يحسب الإجمالي.'],25)

L['php_l5']=mk('الشروط والحلقات',
 'البرنامج بياخد قرارات ويكرر شغل. PHP فيها if وmatch وحلقات for/foreach/while.',
 'if / elseif / else. match (PHP 8) بترجع قيمة وبتقارن بـ===. for للعد، foreach للمصفوفات، while للشرط. break وcontinue. المقارنة: == بتقارن القيمة بعد التحويل، === بتقارن القيمة والنوع (استخدمها دائمًا).',
 [('if','لو.'),('elseif','ولو.'),('match','اختيار من متعدد.'),('for','حلقة عد.'),('while','حلقة بشرط.'),('===','مقارنة بالنوع.')],
 ['اعمل if/else.','استخدم match.','اطبع بـfor.','استخدم while.'],
 [('شروط',C('<?php','$scores = [95, 82, 68, 45];','','foreach ($scores as $score) {','    if ($score >= 90) {','        $grade = "ممتاز";','    } elseif ($score >= 75) {','        $grade = "جيد جدًا";','    } elseif ($score >= 50) {','        $grade = "ناجح";','    } else {','        $grade = "راسب";','    }','    echo "$score -> $grade\\n";','}','','echo "---\\n";','echo 5 == "5" ? "==" : "!=", "\\n";','echo 5 === "5" ? "===" : "!==", "\\n";')),
  ('match وحلقات',C('<?php','$days = [1, 6, 9];','','foreach ($days as $d) {','    $type = match (true) {','        $d >= 1 && $d <= 5 => "يوم دراسة",','        $d === 6 || $d === 7 => "أجازة",','        default => "مش يوم",','    };','    echo "$d: $type\\n";','}','','for ($i = 1; $i <= 5; $i++) {','    echo $i * 7, " ";','}','echo "\\n";','','$count = 3;','while ($count > 0) {','    echo "باقي $count\\n";','    $count--;','}','','for ($i = 1; $i <= 10; $i++) {','    if ($i % 2 !== 0) continue;','    if ($i > 6) break;','    echo $i, " ";','}','echo "\\n";'))],
 [('استخدام == بدل ===','"0" == false بترجع true. استخدم ===.'),
  ('نسيان زيادة عداد while','حلقة لا نهائية.')],
 'اطبع الأعداد الزوجية من 1 لـ20 ومجموعها باستخدام حلقة.',
 '<?php\n// اكتب هنا',
 C('<?php','$sum = 0;','for ($i = 1; $i <= 20; $i++) {','    if ($i % 2 === 0) {','        echo $i, " ";','        $sum += $i;','    }','}','echo "\\nالمجموع: $sum\\n";'),
 [q('المقارنة بالنوع بـ؟',['===','==','=','eq'],0,'===.'),q('اختيار متعدد في PHP 8 بـ؟',['match','switch only','when','case'],0,'match.'),q('الخروج من الحلقة بـ؟',['break','stop','exit','end'],0,'break.'),q('التخطي بـ؟',['continue','next','skip','pass'],0,'continue.')],
 ['if/elseif/else.','match للاختيار.','=== للمقارنة الآمنة.'],
 'اطبع جدول ضرب 1..5 بشكل منظم باستخدام حلقتين.',['يستخدم حلقتين.','ينسق المخرجات.','ينهي الأسطر.'],25)

L['php_l6']=mk('الدوال',
 'الدالة بتجمع كود له اسم، وبتمنع تكرار. في PHP الدوال بتتقري من أي مكان في الملف.',
 'function name($a, $b = 2) { return $a + $b; }. نوع الإرجاع: function f(): int. المعاملات بالاسم: f(b: 3). الدالة السهمية: fn($x) => $x * 2. المتغيرات جوه الدالة مش بتشوف اللي بره إلا بـglobal (تجنبها).',
 [('function','تعريف دالة.'),('return','إرجاع.'),('default','قيمة افتراضية.'),('void','مفيش إرجاع.'),('fn','دالة سهمية.')],
 ['اكتب دالة.','استخدم معامل افتراضي.','حدد نوع الإرجاع.','جرب دالة سهمية.'],
 [('دوال أساسية',C('<?php','function square(int $x): int {','    return $x * $x;','}','','function greet(string $name = "زائر"): string {','    return "أهلًا $name";','}','','function showInfo(string $name, int $age): void {','    echo "$name عنده $age سنة\\n";','}','','echo square(5), "\\n";','echo greet(), "\\n";','echo greet("يوسف"), "\\n";','showInfo("منى", 22);')),
  ('دوال متقدمة',C('<?php','function invoiceTotal(float $price, int $qty = 1, float $tax = 0.14): float {','    return $price * $qty * (1 + $tax);','}','','echo invoiceTotal(100, 3), "\\n";','echo invoiceTotal(qty: 2, price: 50), "\\n";','echo invoiceTotal(100, 3, 0), "\\n";','','$double = fn($x) => $x * 2;','echo $double(21), "\\n";','','function average(int ...$nums): float {','    if (count($nums) === 0) return 0.0;','    return array_sum($nums) / count($nums);','}','','echo average(10, 20, 30), "\\n";','echo average(), "\\n";'))],
 [('نسيان return','الدالة هترجع null.'),
  ('استخدام متغير خارجي بدون تمريره','استخدم معامل بدل global.')],
 'اكتب دالة بتحسب متوسط مصفوفة درجات ودالة بتطبع التقدير.',
 '<?php\n// اكتب هنا',
 C('<?php','function average(array $scores): float {','    if (count($scores) === 0) return 0.0;','    return array_sum($scores) / count($scores);','}','','function grade(float $avg): string {','    return match (true) {','        $avg >= 90 => "ممتاز",','        $avg >= 75 => "جيد جدًا",','        $avg >= 50 => "ناجح",','        default => "راسب",','    };','}','','$scores = [90, 80, 70];','$avg = average($scores);','echo "المتوسط: $avg\\n";','echo "التقدير: ", grade($avg), "\\n";'),
 [q('تعريف الدالة بـ؟',['function','def','fun','func'],0,'function.'),q('الإرجاع بـ؟',['return','yield','out','give'],0,'return.'),q('الدالة السهمية بـ؟',['fn','lambda','arrow','=>'],0,'fn.'),q('مفيش إرجاع نوعها؟',['void','null','none','unit'],0,'void.')],
 ['function للدوال.','return للإرجاع.','fn للسهمية.'],
 'اكتب دالة بتحسب سعر بعد خصم متغير واستخدمها على 3 أسعار.',['يستخدم معامل افتراضي.','يستخدم named arguments.','يطبع النتائج.'],30)
