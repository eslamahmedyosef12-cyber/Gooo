# -*- coding: utf-8 -*-
import sys,os
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from _common import mk,q
def C(*lines): return '\n'.join(lines)
L={}

L['php_l10']=mk('النصوص المتقدمة وRegex',
 'التحقق من إيميل أو تنظيف نص أو استخراج أرقام: كله بيتعمل بالتعبيرات النمطية (regex).',
 'preg_match بترجع 1 لو لقيت و0 لو لأ، والنتائج في مصفوفة. preg_match_all لكل النتايج. preg_replace للاستبدال. preg_split للتقسيم. الفواصل / هي حدود النمط، وu في الآخر بتخلي العربي يشتغل صح.',
 [('preg_match','بحث بنمط.'),('regex','تعبير نمطي.'),('preg_replace','استبدال بنمط.'),('preg_split','تقسيم بنمط.'),('u','دعم يونيكود.')],
 ['اختبر إيميل.','استخرج أرقام.','استبدل مسافات.','قسّم نص.'],
 [('تحقق واستخراج',C('<?php','$emails = ["a@b.com", "غلط", "user.name@site.co", "x@y"];','foreach ($emails as $e) {','    $ok = preg_match("/^[\\w.+-]+@[\\w-]+\\.[\\w.]+$/", $e);','    echo $e, ": ", $ok ? "صح" : "غلط", "\\n";','}','','$text = "الطلب 12 فيه 3 منتجات بسعر 250";','preg_match_all("/\\d+/", $text, $m);','echo "الأرقام: ", implode(", ", $m[0]), "\\n";','','$clean = preg_replace("/\\s+/u", " ", "  يوسف   بيتعلم   PHP ");','echo "[", trim($clean), "]\\n";','','print_r(preg_split("/[ ,]+/u", "أ,ب ج  د"));')),
  ('استبدال وتنظيف',C('<?php','$phone = "+20 100 123 4567";','$digits = preg_replace("/\\D/", "", $phone);','echo "الأرقام: $digits\\n";','','$text = "كلمة سر كلمة";','echo preg_replace("/كلمة/u", "***", $text), "\\n";','','$html = "<b>يوسف</b> <script>alert(1)</script>";','echo strip_tags($html), "\\n";','','echo htmlspecialchars("<b>نص</b>", ENT_QUOTES, "UTF-8"), "\\n";','','echo "عدد الكلمات: ", str_word_count("hello world php"), "\\n";'))],
 [('نسيان / في حدود النمط','النمط لازم يكون بين فاصلين.'),
  ('نسيان u مع العربي','ممكن التقسيم يغلط على الحروف العربية.')],
 'اكتب برنامج يتحقق من رقم موبايل مصري (11 رقم يبدأ بـ01) باستخدام regex.',
 '<?php\n// اكتب هنا',
 C('<?php','$numbers = ["01012345678", "12345", "01198765432", "0101234"];','foreach ($numbers as $n) {','    $ok = preg_match("/^01[0125]\\d{8}$/", $n);','    echo $n, ": ", $ok ? "صح" : "غلط", "\\n";','}'),
 [q('البحث بنمط بـ؟',['preg_match','preg_replace','preg_split','strpos'],0,'preg_match.'),q('كل النتايج بـ؟',['preg_match_all','preg_match','preg_split','preg_grep'],0,'preg_match_all.'),q('الاستبدال بنمط بـ؟',['preg_replace','str_replace only','preg_split','preg_match'],0,'preg_replace.'),q('حرف u بيعمل؟',['دعم يونيكود','يجعل النمط أسرع','يلغي الحالة','يضيف سطر'],0,'دعم يونيكود.')],
 ['preg_match للتحقق.','preg_replace للتنظيف.','u للعربي.'],
 'نظّف نص من المسافات الزيادة واطبع عدد كلماته.',['يستخدم preg_replace.','يستخدم preg_split.','يطبع العدد.'],30)

L['php_l11']=mk('التاريخ والوقت',
 'أي تطبيق فيه تواريخ: إنشاء حساب، موعد، مدة درس. PHP فيها date وDateTime.',
 'date("Y-m-d") بتطبع التاريخ الحالي بصيغة. strtotime("+7 days") بتحول نص لوقت. DateTime أوضح للعمليات: new DateTime، modify، diff، format. DateInterval للمدد. date_default_timezone_set لتحديد التوقيت.',
 [('date','تنسيق التاريخ.'),('strtotime','نص لوقت.'),('DateTime','كائن تاريخ.'),('diff','الفرق بين تاريخين.'),('DateInterval','مدة.')],
 ['اطبع تاريخ.','احسب فرق.','ضيف أيام.','نسّق التاريخ.'],
 [('تواريخ',C('<?php','date_default_timezone_set("Africa/Cairo");','','$start = new DateTime("2026-12-05");','$exam = new DateTime("2026-12-20");','','echo "البداية: ", $start->format("Y-m-d"), "\\n";','echo "الامتحان: ", $exam->format("Y-m-d l"), "\\n";','','$diff = $start->diff($exam);','echo "باقي ", $diff->days, " يوم\\n";','','$week = new DateInterval("P7D");','$start->add($week);','echo "بعد أسبوع: ", $start->format("Y-m-d"), "\\n";','','echo "اليوم: ", date("Y-m-d"), "\\n";','echo "بعد 3 أيام: ", date("Y-m-d", strtotime("+3 days")), "\\n";')),
  ('حسابات زمنية',C('<?php','$created = new DateTime("2026-11-01 10:30:00");','$now = new DateTime("2026-12-05 09:00:00");','','$age = $created->diff($now);','echo "منذ ", $age->days, " يوم و ", $age->h, " ساعة\\n";','','$minutes = 135;','$h = intdiv($minutes, 60);','$m = $minutes % 60;','echo "$minutes دقيقة = {$h}س {$m}د\\n";','','$ts = strtotime("2026-12-05 08:00:00");','echo "توقيت يونكس: $ts\\n";','echo "بصيغة مقروءة: ", date("D, d M Y H:i", $ts), "\\n";','','$deadline = (new DateTime("2026-12-31"))->diff(new DateTime("2026-12-05"));','echo "باقي على آخر السنة: ", $deadline->days, " يوم\\n";'))],
 [('الاعتماد على توقيت السيرفر','حدد التوقيت بـdate_default_timezone_set.'),
  ('نسيان أن diff بيرجع كائن','استخدم ->days مش القيمة نفسها.')],
 'احسب عمرك بالأيام من تاريخ ميلادك لتاريخ ثابت واطبع السنوات كمان.',
 '<?php\n// اكتب هنا',
 C('<?php','$birth = new DateTime("2007-07-07");','$now = new DateTime("2026-12-05");','$diff = $birth->diff($now);','echo "العمر: ", $diff->y, " سنة و ", $diff->m, " شهر و ", $diff->d, " يوم\\n";','echo "بالأيام: ", $diff->days, " يوم\\n";'),
 [q('تنسيق التاريخ بـ؟',['date','time','now','format'],0,'date.'),q('نص لوقت بـ؟',['strtotime','parse','toTime','date'],0,'strtotime.'),q('الفرق بين تاريخين بـ؟',['diff','sub','minus','between'],0,'diff.'),q('عدد أيام الفرق بـ؟',['days','d','count','total'],0,'days.')],
 ['date للتنسيق.','strtotime للتحويل.','DateTime للعمليات.'],
 'اطبع تاريخ النهاردة وبعد 30 يوم والفرق بالأيام.',['يستخدم DateTime.','يستخدم diff.','ينسق التاريخ.'],25)

L['php_l12']=mk('الاستثناءات',
 'الأخطاء بتحصل: بيانات غلط، ملف مش موجود، قسمة على صفر. PHP فيها try/catch/throw زي باقي اللغات.',
 'try { } catch (Exception $e) { }. throw new Exception("رسالة"). finally بيتنفذ دائمًا. أنواع: InvalidArgumentException وRuntimeException. Exception كلاس أساس، وتقدر تعمل كلاس استثناء خاص بيك. رسالة الخطأ بـ$e->getMessage().',
 [('try','جرّب.'),('catch','امسك.'),('throw','ارمي.'),('finally','يتنفذ دائمًا.'),('Exception','كلاس الخطأ.')],
 ['جرب try/catch.','ارمي استثناء.','اعمل كلاس خطأ.','استخدم finally.'],
 [('تحويل آمن',C('<?php','function toIntOrNull(string $text): ?int {','    try {','        if (!is_numeric($text)) {','            throw new InvalidArgumentException("مش رقم: $text");','        }','        return (int)$text;','    } catch (InvalidArgumentException $e) {','        echo "خطأ: ", $e->getMessage(), "\\n";','        return null;','    } finally {','        echo "خلصنا المحاولة\\n";','    }','}','','echo var_export(toIntOrNull("42"), true), "\\n";','echo var_export(toIntOrNull("abc"), true), "\\n";','','$sum = 0;','foreach (["10", "x", "20"] as $v) {','    $sum += toIntOrNull($v) ?? 0;','}','echo "المجموع: $sum\\n";')),
  ('استثناء خاص',C('<?php','class InsufficientFunds extends Exception {}','','class Account {','    public function __construct(private float $balance) {}','','    public function withdraw(float $amount): void {','        if ($amount <= 0) {','            throw new InvalidArgumentException("المبلغ لازم يكون موجب");','        }','        if ($amount > $this->balance) {','            throw new InsufficientFunds("الرصيد مش كافي: {$this->balance}");','        }','        $this->balance -= $amount;','        echo "تم السحب $amount، الباقي {$this->balance}\\n";','    }','}','','$acc = new Account(500);','$acc->withdraw(200);','try {','    $acc->withdraw(1000);','} catch (InsufficientFunds $e) {','    echo "فشل: ", $e->getMessage(), "\\n";','}','try {','    $acc->withdraw(-5);','} catch (InvalidArgumentException $e) {','    echo "فشل: ", $e->getMessage(), "\\n";','}'))],
 [('مسك Exception عام','بيخفي أخطاء برمجية. امسك النوع المتوقع.'),
  ('نسيان finally','مهم لقفل الموارد.')],
 'اكتب دالة بتحول نص لرقم وترمي استثناء لو غلط، واستخدمها في try/catch.',
 '<?php\n// اكتب هنا',
 C('<?php','function parseNumber(string $text): int {','    if (!is_numeric($text)) {','        throw new InvalidArgumentException("قيمة غلط: $text");','    }','    return (int)$text;','}','','foreach (["25", "abc"] as $t) {','    try {','        echo parseNumber($t), "\\n";','    } catch (InvalidArgumentException $e) {','        echo "خطأ: ", $e->getMessage(), "\\n";','    }','}'),
 [q('رمي استثناء بـ؟',['throw','raise','error','panic'],0,'throw.'),q('finally بيتنفذ؟',['دائمًا','لو فيه خطأ فقط','لو مفيش خطأ فقط','أبدًا'],0,'دائمًا.'),q('رسالة الخطأ بـ؟',['getMessage','message','getError','text'],0,'getMessage.'),q('الاستثناء الخاص بـ؟',['extends Exception','implements Exception','new Exception','class Exception'],0,'extends Exception.')],
 ['try/catch/throw.','finally للتنظيف.','استثناء خاص للوضوح.'],
 'اكتب برنامج يقسم رقمين ويطبع رسالة خطأ عند القسمة على صفر.',['يستخدم throw.','يستخدم try/catch.','يطبع رسالة واضحة.'],25)
