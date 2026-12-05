# -*- coding: utf-8 -*-
import sys,os
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from _common import mk,q
def C(*lines): return '\n'.join(lines)
L={}

L['php_l16']=mk('الواجهات',
 'الواجهة عقد: بتحدد الدوال اللي الكلاس لازم يطبقها من غير تنفيذ. بتخلي الكود يقبل أنواع مختلفة بنفس الشكل.',
 'interface Notifier { public function send(string $msg): string; }. الكلاس بيعمل implements Notifier ويطبق الدوال. الكلاس يقدر يطبق أكتر من واجهة. الواجهة ممكن يكون فيها ثوابت. type hint بالواجهة بيسمح بأي كلاس بيطبقها.',
 [('interface','عقد دوال.'),('implements','تطبيق الواجهة.'),('type hint','تحديد النوع.'),('contract','اتفاق.'),('polymorphism','أشكال متعددة.')],
 ['اعمل واجهة.','طبقها في كلاس.','استخدمها كنوع.','اطبع النتيجة.'],
 [('واجهة وتطبيق',C('<?php','interface Notifier {','    public function send(string $msg): string;','}','','class EmailNotifier implements Notifier {','    public function send(string $msg): string {','        return "إيميل: $msg";','    }','}','','class SmsNotifier implements Notifier {','    public function send(string $msg): string {','        return "رسالة: $msg";','    }','}','','function notifyAll(array $channels, string $msg): void {','    foreach ($channels as $c) {','        echo $c->send($msg), "\\n";','    }','}','','notifyAll([new EmailNotifier(), new SmsNotifier()], "الدرس الجديد متاح");')),
  ('واجهتين مع بعض',C('<?php','interface Jsonable {','    public function toJson(): string;','}','','interface Printable {','    public function printLine(): void;','}','','class Lesson implements Jsonable, Printable {','    public function __construct(public string $title, public int $minutes) {}','','    public function toJson(): string {','        return json_encode(["title" => $this->title, "minutes" => $this->minutes], JSON_UNESCAPED_UNICODE);','    }','','    public function printLine(): void {','        echo $this->title, " (", $this->minutes, " د)\\n";','    }','}','','$l = new Lesson("المتغيرات", 25);','$l->printLine();','echo $l->toJson(), "\\n";','','$list = [new Lesson("الدوال", 30), new Lesson("المصفوفات", 35)];','echo json_encode(array_map(fn($x) => json_decode($x->toJson(), true), $list), JSON_UNESCAPED_UNICODE), "\\n";'))],
 [('نسيان تطبيق دالة من الواجهة','PHP هترمي خطأ fatal. لازم كل الدوال.'),
  ('استخدام abstract class بدل interface','الواجهة أخف لما مفيش كود مشترك.')],
 'اعمل interface PaymentMethod فيه label وpay، وطبقه بكاش وكارت واطبع النتيجة.',
 '<?php\n// اكتب هنا',
 C('<?php','interface PaymentMethod {','    public function label(): string;','    public function pay(float $amount): string;','}','','class Cash implements PaymentMethod {','    public function label(): string { return "كاش"; }','    public function pay(float $amount): string { return "دفعت $amount كاش"; }','}','','class Card implements PaymentMethod {','    public function label(): string { return "فيزا"; }','    public function pay(float $amount): string { return "تم خصم $amount من الكارت"; }','}','','foreach ([new Cash(), new Card()] as $m) {','    echo $m->label(), ": ", $m->pay(250), "\\n";','}'),
 [q('الواجهة بـ؟',['interface','abstract','class','trait'],0,'interface.'),q('التطبيق بـ؟',['implements','extends','with','use'],0,'implements.'),q('الكلاس يقدر يطبق كام واجهة؟',['أكتر من واحدة','واحدة بس','صفر','حسب PHP'],0,'أكتر من واحدة.'),q('الواجهة بتحدد؟',['شكل الدوال','الكود الكامل','الخصائص الخاصة','الملفات'],0,'شكل الدوال.')],
 ['interface للعقود.','implements للتطبيق.','الواجهة كنوع للـpolymorphism.'],
 'اعمل interface Shape فيه area وname واطبقها على 3 أشكال واطبع الأكبر.',['يستخدم interface.','يستخدم implements.','يحسب الأكبر.'],30)

L['php_l17']=mk('traits وstatic',
 'PHP مفيهاش وراثة متعددة، لكن فيها traits: كود بيتنسخ جوه أي كلاس. وstatic للأعضاء اللي بتخص الكلاس نفسه.',
 'trait Logger { public function log($m) { ... } } وclass Service { use Logger; }. trait بياخد كود جاهز. static بيخص الكلاس: self::$count وstatic::method(). const للثوابت، وself::CONST. الأعضاء الثابتة بتتشارك بين كل الكائنات.',
 [('trait','كود مشترك.'),('use','إضافة trait.'),('static','بيخص الكلاس.'),('self','الكلاس نفسه.'),('const','ثابت.')],
 ['اعمل trait.','ضيفه لكلاس.','استخدم static.','اطبع الثوابت.'],
 [('trait',C('<?php','trait Timestamped {','    public function now(): string {','        return date("H:i");','    }','}','','trait Loggable {','    public function log(string $msg): void {','        echo "[", $this->now(), "] $msg\\n";','    }','}','','class Order {','    use Timestamped, Loggable;','','    public function __construct(public string $item) {}','','    public function place(): void {','        $this->log("تم طلب {$this->item}");','    }','}','','date_default_timezone_set("Africa/Cairo");','$o = new Order("كتاب PHP");','$o->place();','$o->log("جاهز للتوصيل");')),
  ('static وثوابت',C('<?php','class Counter {','    private static int $count = 0;','    public const MAX = 5;','','    public function __construct() {','        self::$count++;','    }','','    public static function total(): int {','        return self::$count;','    }','}','','new Counter();','new Counter();','new Counter();','echo "عدد الكائنات: ", Counter::total(), "\\n";','echo "الحد الأقصى: ", Counter::MAX, "\\n";','','class Config {','    public static array $settings = ["lang" => "ar"];','','    public static function get(string $key): string {','        return self::$settings[$key] ?? "";','    }','}','','Config::$settings["theme"] = "dark";','echo Config::get("theme"), "\\n";'))],
 [('استخدام $this في static','مش متاح. استخدم self::.'),
  ('نسيان use للـtrait','الكود مش هيتضاف والكلاس مش هيلاقي الدوال.')],
 'اعمل trait فيه دالة حساب الضريبة واستخدمه في كلاسين مختلفين.',
 '<?php\n// اكتب هنا',
 C('<?php','trait Taxable {','    public function withTax(float $price, float $rate = 0.14): float {','        return $price * (1 + $rate);','    }','}','','class Product {','    use Taxable;','    public function __construct(public string $name, public float $price) {}','}','','class Service {','    use Taxable;','    public function __construct(public string $name, public float $fee) {}','}','','$p = new Product("كتاب", 100);','$s = new Service("توصيل", 50);','echo $p->name, ": ", $p->withTax($p->price), "\\n";','echo $s->name, ": ", $s->withTax($s->fee), "\\n";'),
 [q('إضافة trait بـ؟',['use','with','extends','implements'],0,'use.'),q('الأعضاء الثابتة بتنادي بـ؟',['::','->','.','$'],0,'::.'),q('self بيشير لـ؟',['الكلاس نفسه','الكائن','الأب','المكتبة'],0,'الكلاس.'),q('const بتعمل؟',['ثابت','متغير','دالة','كلاس'],0,'ثابت.')],
 ['traits للكود المشترك.','static للكلاس.','self/:: للأعضاء الثابتة.'],
 'اعمل كلاس فيه static لعدّ الطلبات وconst لأقصى عدد، واطبعهم.',['يستخدم static.','يستخدم const.','يطبع النتائج.'],30)

L['php_l18']=mk('Namespaces والتنظيم',
 'المشاريع الكبيرة فيها أسماء متكررة. الـnamespace بيمنع التعارض، والـautoload بيلاقي الكلاس من غير require لكل ملف.',
 'namespace App\\Models; في أول الملف. الاستخدام: new \\App\\Models\\User() أو use App\\Models\\User. الكلاس في namespace تاني بنفس الاسم مش بيتعارض. spl_autoload_register بيربط اسم الكلاس بمسار الملف، وده اللي Composer بيعمله.',
 [('namespace','نطاق أسماء.'),('use','اختصار استيراد.'),('autoload','تحميل تلقائي.'),('composer','مدير الحزم.'),('PSR-4','معيار المسارات.')],
 ['اعمل namespace.','استخدم use.','جرب كلاسين بنفس الاسم.','اطبع النتيجة.'],
 [('namespace',C('<?php','namespace App\\Models {','    class User {','        public function __construct(public string $name) {}','        public function hello(): string { return "مستخدم: {$this->name}"; }','    }','}','','namespace App\\Services {','    use App\\Models\\User;','','    class Greeter {','        public function greet(User $u): string {','            return "أهلاً " . $u->name;','        }','    }','}','','namespace {','    $u = new App\\Models\\User("يوسف");','    echo $u->hello(), "\\n";','','    $g = new App\\Services\\Greeter();','    echo $g->greet($u), "\\n";','}')),
  ('autoload مبسط',C('<?php','namespace Shop {','    class Cart {','        private array $items = [];','        public function add(string $i): void { $this->items[] = $i; }','        public function count(): int { return count($this->items); }','    }','}','','namespace {','    spl_autoload_register(function (string $class) {','        echo "بنحاول نحمّل: $class\\n";','    });','','    $cart = new Shop\\Cart();','    $cart->add("كتاب");','    $cart->add("قلم");','    echo "عدد العناصر: ", $cart->count(), "\\n";','}'))],
 [('نسيان \\ قبل الاسم الكامل','جوه namespace، الاسم بيبقى نسبي. استخدم use أو \\ كامل.'),
  ('أكتر من namespace بدون أقواس','استخدم أسلوب { } لما يكون فيه أكتر من namespace في ملف.')],
 'اعمل namespace فيه كلاس Calculator واستخدمه من النطاق العام.',
 '<?php\n// اكتب هنا',
 C('<?php','namespace Tools {','    class Calculator {','        public function add(float $a, float $b): float { return $a + $b; }','    }','}','','namespace {','    $c = new Tools\\Calculator();','    echo "الناتج: ", $c->add(2, 3), "\\n";','}'),
 [q('الـnamespace بيتكتب؟',['namespace X;','package X;','module X;','ns X;'],0,'namespace X;.'),q('استيراد اختصار بـ؟',['use','import','require','include'],0,'use.'),q('التحميل التلقائي بـ؟',['spl_autoload_register','autoload()','require_all','composer فقط'],0,'spl_autoload_register.'),q('معيار مسارات Composer؟',['PSR-4','PSR-1','PHP-8','JSON'],0,'PSR-4.')],
 ['namespace لمنع التعارض.','use للاختصار.','autoload للتحميل.'],
 'نظّم كلاسين في namespace منفصلين واستخدمهم.',['يستخدم namespace.','يستخدم use.','يطبع النتائج.'],30)
