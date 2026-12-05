# -*- coding: utf-8 -*-
import sys,os
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from _common import mk,q
def C(*lines): return '\n'.join(lines)
L={}

L['php_l7']=mk('دوال المصفوفات',
 'PHP فيها مكتبة ضخمة للمصفوفات. بيها بتفلتر وترتب وتحول في سطر واحد بدل حلقات طويلة.',
 'array_map بتحول كل عنصر، array_filter بترجع اللي يحقق شرط (بتحافظ على المفاتيح)، array_reduce بتجمع لقيمة واحدة، usort بترتب بدالة مقارنة، array_column بتاخد عمود من مصفوفة متعددة، array_merge وarray_slice وarray_unique. array_values لإعادة ترقيم المفاتيح.',
 [('array_map','تحويل كل عنصر.'),('array_filter','فلترة.'),('array_reduce','تجميع لقيمة.'),('usort','ترتيب بدالة.'),('array_column','عمود من مصفوفة.'),('array_values','إعادة ترقيم.')],
 ['فلتر مصفوفة.','حول بـarray_map.','رتب بـusort.','اجمع بـarray_reduce.'],
 [('فلترة وتحويل',C('<?php','$nums = [5, 12, 7, 20, 3, 18];','','echo "الكل: ", implode(", ", $nums), "\\n";','$big = array_filter($nums, fn($n) => $n > 6);','echo "أكبر من 6: ", implode(", ", $big), "\\n";','$even = array_filter($nums, fn($n) => $n % 2 === 0);','echo "الزوجي: ", implode(", ", array_values($even)), "\\n";','','$doubled = array_map(fn($n) => $n * 2, $nums);','echo "الضعف: ", implode(", ", $doubled), "\\n";','','echo "المجموع: ", array_sum($nums), "\\n";','echo "المتوسط: ", array_sum($nums) / count($nums), "\\n";','echo "المجموع بـreduce: ", array_reduce($nums, fn($c, $n) => $c + $n, 0), "\\n";')),
  ('ترتيب بجدول بيانات',C('<?php','$students = [','    ["name" => "يوسف", "score" => 88],','    ["name" => "علي", "score" => 62],','    ["name" => "منى", "score" => 95],','];','','echo "الأسماء: ", implode(", ", array_column($students, "name")), "\\n";','echo "الدرجات: ", implode(", ", array_column($students, "score")), "\\n";','echo "المجموع: ", array_sum(array_column($students, "score")), "\\n";','','usort($students, fn($a, $b) => $b["score"] <=> $a["score"]);','foreach ($students as $s) {','    echo $s["name"], ": ", $s["score"], "\\n";','}','','$names = array_column($students, "name", "score");','print_r($names);'))],
 [('نسيان array_values بعد array_filter','المفاتيح بتفضل متقطعة. استخدم array_values لو محتاج ترقيم جديد.'),
  ('مقارنة بـ- بدل <=>','<=> بترجع -1/0/1 وهي الأأمن في الترتيب.')],
 'اعمل مصفوفة منتجات، اطبع اللي فوق 100 مرتبة تنازليًا ومجموعها.',
 '<?php\n// اكتب هنا',
 C('<?php','$items = [','    ["name" => "كيبورد", "price" => 250],','    ["name" => "ماوس", "price" => 80],','    ["name" => "شاشة", "price" => 1800],','    ["name" => "كابل", "price" => 30],','];','','$expensive = array_filter($items, fn($i) => $i["price"] > 100);','usort($expensive, fn($a, $b) => $b["price"] <=> $a["price"]);','foreach ($expensive as $i) {','    echo $i["name"], ": ", $i["price"], "\\n";','}','echo "المجموع: ", array_sum(array_column($expensive, "price")), "\\n";'),
 [q('التحويل بـ؟',['array_map','array_filter','array_reduce','usort'],0,'array_map.'),q('الفلترة بـ؟',['array_filter','array_map','array_column','array_merge'],0,'array_filter.'),q('التجميع لقيمة واحدة بـ؟',['array_reduce','array_sum only','array_map','count'],0,'array_reduce.'),q('عمود من مصفوفة متعددة بـ؟',['array_column','array_keys','array_values','array_slice'],0,'array_column.')],
 ['array_map/filter/reduce.','usort للترتيب.','array_column للأعمدة.'],
 'اعمل جدول طلاب واطبع أعلى 3 درجات وأسماءهم.',['يستخدم usort.','يستخدم array_slice.','يطبع النتائج.'],30)

L['php_l8']=mk('المصفوفات المتعددة',
 'البيانات الحقيقية متعددة المستويات: طالب عنده درجات، طلب عنده منتجات. لازم تعرف تلف وتوصل للقيم.',
 'مصفوفة متعددة = مصفوفة جواها مصفوفات. الوصول بـ$data[0]["name"]. اللف بحلقتين. الدوال: array_column وarray_sum وarray_map على مستوى أعمق، وarray_walk. count($arr, COUNT_RECURSIVE) للعدد الكلي.',
 [('multidimensional','متعددة المستويات.'),('nested','جواها حاجات.'),('array_walk','تنفيذ على كل عنصر.'),('COUNT_RECURSIVE','عد كل المستويات.')],
 ['اعمل مصفوفة متعددة.','اطبع قيمة جواها.','الف بحلقتين.','احسب إحصاء.'],
 [('جدول طلاب',C('<?php','$classes = [','    "أ" => [','        ["name" => "يوسف", "scores" => [88, 92, 79]],','        ["name" => "علي", "scores" => [62, 70, 58]],','    ],','    "ب" => [','        ["name" => "منى", "scores" => [95, 98, 91]],','    ],','];','','foreach ($classes as $className => $students) {','    echo "مجموعة $className\\n";','    foreach ($students as $s) {','        $avg = array_sum($s["scores"]) / count($s["scores"]);','        echo "  ", $s["name"], ": ", number_format($avg, 1), "\\n";','    }','}','','echo "عدد الطلاب الكلي: ", count($classes["أ"]) + count($classes["ب"]), "\\n";')),
  ('تجميع وحساب',C('<?php','$orders = [','    ["item" => "كتاب", "amount" => 100, "category" => "تعليم"],','    ["item" => "كورس", "amount" => 200, "category" => "تعليم"],','    ["item" => "نت", "amount" => 400, "category" => "فواتير"],','];','','$byCategory = [];','foreach ($orders as $o) {','    $cat = $o["category"];','    $byCategory[$cat] = ($byCategory[$cat] ?? 0) + $o["amount"];','}','','foreach ($byCategory as $cat => $total) {','    echo "$cat: $total\\n";','}','','arsort($byCategory);','echo "أعلى تصنيف: ", array_key_first($byCategory), "\\n";','echo "الإجمالي: ", array_sum(array_column($orders, "amount")), "\\n";'))],
 [('نسيان مستوى في الوصول','$data["name"] مش $data[0]["name"]. اطبع بـprint_r الأول.'),
  ('تعديل المصفوفة جوه foreach بالقيمة','التعديل مش بيأثر. استخدم &$v أو عدل بالفهرس.')],
 'اعمل مصفوفة فصول وطلاب ودرجات، واطبع متوسط كل فصل.',
 '<?php\n// اكتب هنا',
 C('<?php','$classes = [','    "أ" => [80, 90, 70],','    "ب" => [95, 85],','];','','foreach ($classes as $name => $scores) {','    $avg = array_sum($scores) / count($scores);','    echo "فصل $name: ", number_format($avg, 1), "\\n";','}'),
 [q('الوصول لعنصر جوه مصفوفة متعددة بـ؟',['$a[0]["x"]','$a["x"][0] دائمًا','$a.0.x','$a->0->x'],0,'$a[0]["x"].'),q('التعديل جوه foreach بالقيمة؟',['مش بيأثر','بيأثر','بيحذف','بيوقف'],0,'مش بيأثر.'),q('أعلى قيمة في تجميع بمفاتيح بـ؟',['arsort','sort','ksort','shuffle'],0,'arsort.'),q('أول مفتاح بـ؟',['array_key_first','first','array_keys()[0] فقط','key'],0,'array_key_first.')],
 ['المصفوفات المتعددة للبيانات الحقيقية.','حلقتين للف.','arsort للتجميع.'],
 'اعمل مصفوفة طلبات واحسب مجموع كل تصنيف وأعلى تصنيف.',['يستخدم مصفوفة متعددة.','يجمع بمفاتيح.','يطبع النتائج.'],30)

L['php_l9']=mk('JSON في PHP',
 'الويب بيتكلم JSON. PHP فيها json_encode وjson_decode جاهزين، وده أساس أي API.',
 'json_encode($data) بتحول مصفوفة أو كائن لنص JSON. json_decode($text, true) بترجع مصفوفة (بدون true بترجع كائن). الخيارات: JSON_PRETTY_PRINT وJSON_UNESCAPED_UNICODE (مهم للعربي). الأخطاء: json_last_error وjson_last_error_msg.',
 [('json_encode','تحويل لنص JSON.'),('json_decode','قراءة JSON.'),('JSON_UNESCAPED_UNICODE','عربي مقروء.'),('assoc','مصفوفة بمفاتيح.'),('json_last_error','خطأ JSON.')],
 ['حول مصفوفة لـJSON.','ارجع اقرأها.','جرب الخيارات.','اطبع النتيجة.'],
 [('تشفير وفك',C('<?php','$data = [','    "name" => "يوسف",','    "age" => 19,','    "skills" => ["PHP", "MySQL"],','    "active" => true,','];','','$json = json_encode($data);','echo $json, "\\n";','echo "الطول: ", strlen($json), "\\n";','','$pretty = json_encode($data, JSON_PRETTY_PRINT | JSON_UNESCAPED_UNICODE);','echo $pretty, "\\n";','','$back = json_decode($json, true);','echo "الاسم: ", $back["name"], "\\n";','echo "المهارات: ", implode(", ", $back["skills"]), "\\n";','echo "عدد المهارات: ", count($back["skills"]), "\\n";')),
  ('API بسيط',C('<?php','$rows = [','    ["id" => 1, "title" => "المتغيرات", "minutes" => 25],','    ["id" => 2, "title" => "الدوال", "minutes" => 30],','];','','$response = [','    "ok" => true,','    "count" => count($rows),','    "total_minutes" => array_sum(array_column($rows, "minutes")),','    "data" => $rows,','];','','echo json_encode($response, JSON_UNESCAPED_UNICODE), "\\n";','','$bad = "{invalid json";','$parsed = json_decode($bad, true);','echo "نتيجة التحليل: ", var_export($parsed, true), "\\n";','echo "الخطأ: ", json_last_error_msg(), "\\n";'))],
 [('نسيان JSON_UNESCAPED_UNICODE','العربي بيطلع \\uXXXX مش مقروء.'),
  ('نسيان true في json_decode','بترجع stdClass. استخدم -> بدل [].')],
 'اعمل مصفوفة درجات، حولها لـJSON عربي مقروء، وارجع اقرأها واطبع المتوسط.',
 '<?php\n// اكتب هنا',
 C('<?php','$scores = ["يوسف" => 88, "منى" => 95];','$json = json_encode($scores, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT);','echo $json, "\\n";','$back = json_decode($json, true);','echo "المتوسط: ", array_sum($back) / count($back), "\\n";','echo "أعلى: ", array_search(max($back), $back), "\\n";'),
 [q('تحويل لـJSON بـ؟',['json_encode','json_decode','toJson','encode'],0,'json_encode.'),q('قراءة JSON بمصفوفة بـ؟',['json_decode($t, true)','json_decode($t)','json_parse','decode'],0,'json_decode($t, true).'),q('العربي المقروء بـ؟',['JSON_UNESCAPED_UNICODE','JSON_PRETTY_PRINT','JSON_FORCE_OBJECT','JSON_NUMERIC_CHECK'],0,'JSON_UNESCAPED_UNICODE.'),q('رسالة آخر خطأ بـ؟',['json_last_error_msg','json_error','json_msg','json_status'],0,'json_last_error_msg.')],
 ['json_encode/decode.','JSON_UNESCAPED_UNICODE للعربي.','json_last_error للأخطاء.'],
 'اعمل استجابة API بسيطة (ok, count, data) واطبعها كـJSON.',['يستخدم json_encode.','يستخدم مصفوفة متعددة.','يطبع نص JSON.'],30)
