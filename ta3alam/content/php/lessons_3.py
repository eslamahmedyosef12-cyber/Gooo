# -*- coding: utf-8 -*-
import sys,os
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from _common import mk,q
def C(*lines): return '\n'.join(lines)
L={}

L['php_l13']=mk('الكلاسات والكائنات',
 'الكلاس قالب والكائن نسخة. من هنا تبدأ تبني كود منظم بدل ما كل حاجة تبقى دوال ومصفوفات متلخبطة.',
 'class Student { public string $name; }. الكائن بـnew Student(). الخصائص والدوال جوه الكلاس، و$this بيرجع للكائن. public/private/protected للوصول. المنشئ __construct بيتنفذ وقت الإنشاء.',
 [('class','قالب الكائن.'),('new','إنشاء كائن.'),('$this','الكائن نفسه.'),('public/private','صلاحية الوصول.'),('__construct','المنشئ.')],
 ['اعمل كلاس.','ضيف خصائص.','اكتب منشئ.','اعمل دالة جوه الكلاس.'],
 [('أول كلاس',C('<?php','class Student {','    public string $name;','    public int $score;','','    public function __construct(string $name, int $score) {','        $this->name = $name;','        $this->score = $score;','    }','','    public function grade(): string {','        return match (true) {','            $this->score >= 90 => "ممتاز",','            $this->score >= 75 => "جيد جدًا",','            $this->score >= 50 => "ناجح",','            default => "راسب",','        };','    }','','    public function info(): string {','        return "{$this->name}: {$this->score} ({$this->grade()})";','    }','}','','$s1 = new Student("يوسف", 88);','$s2 = new Student("علي", 45);','echo $s1->info(), "\\n";','echo $s2->info(), "\\n";')),
  ('قائمة كائنات',C('<?php','class Product {','    public function __construct(','        public string $name,','        public float $price,','        public int $qty = 1','    ) {}','','    public function total(): float {','        return $this->price * $this->qty;','    }','}','','$cart = [','    new Product("كيبورد", 250, 2),','    new Product("ماوس", 120.5),','    new Product("شاشة", 1800),','];','','$sum = 0;','foreach ($cart as $p) {','    echo $p->name, " x", $p->qty, " = ", number_format($p->total(), 2), "\\n";','    $sum += $p->total();','}','echo "الإجمالي: ", number_format($sum, 2), " جنيه\\n";'))],
 [('نسيان $this','الخاصية جوه الكلاس بـ$this->name.'),
  ('نسيان new','$s = Student(...) مش صح، لازم new.')],
 'اعمل كلاس Book فيه عنوان وسعر وصفحات ودالة بترجع وصف الكتاب.',
 '<?php\n// اكتب هنا',
 C('<?php','class Book {','    public function __construct(','        public string $title,','        public float $price,','        public int $pages','    ) {}','','    public function isLong(): bool {','        return $this->pages > 300;','    }','','    public function info(): string {','        $type = $this->isLong() ? "طويل" : "قصير";','        return "{$this->title} - {$this->price} جنيه - $type";','    }','}','','$b = new Book("تعلم PHP", 150, 320);','echo $b->info(), "\\n";'),
 [q('إنشاء كائن بـ؟',['new','create','make','obj'],0,'new.'),q('الكائن نفسه بـ؟',['$this','self','me','obj'],0,'$this.'),q('المنشئ اسمه؟',['__construct','construct','init','__init'],0,'__construct.'),q('الخاصية جوه الكلاس بتتنادي بـ؟',['$this->name','$this.name','this->name','$name'],0,'$this->name.')],
 ['class/new/$this.','__construct للمنشئ.','promoted properties تختصر.'],
 'اعمل كلاس Employee براتب ونسبة خصم واطبع صافي الراتب.',['يكتب كلاس.','يستخدم منشئ.','يطبع النتيجة.'],25)

L['php_l14']=mk('الخصائص والصلاحيات',
 'مش كل حاجة في الكلاس لازم تكون مكشوفة. الصلاحيات بتحمي البيانات من التعديل الغلط.',
 'public مفتوح للكل، protected للكلاس وأولاده، private للكلاس بس. الخصائص المكتوبة بأنواع (typed properties) بتمنع قيم غلط. getter/setter للتحكم. readonly (PHP 8.1) للقيمة اللي بتتعين مرة واحدة. constructor promotion بيختصر التعريف.',
 [('public','مفتوح.'),('protected','للكلاس وأولاده.'),('private','للكلاس فقط.'),('readonly','بتتعين مرة.'),('setter','دالة تعديل.')],
 ['اعمل خاصية private.','اكتب getter.','اكتب setter بتحقق.','جرب readonly.'],
 [('تغليف',C('<?php','class BankAccount {','    private float $balance = 0;','','    public function __construct(','        public readonly string $owner','    ) {}','','    public function deposit(float $amount): void {','        if ($amount <= 0) {','            throw new InvalidArgumentException("المبلغ لازم موجب");','        }','        $this->balance += $amount;','    }','','    public function getBalance(): float {','        return $this->balance;','    }','}','','$acc = new BankAccount("يوسف");','$acc->deposit(500);','$acc->deposit(250);','echo $acc->owner, " رصيده: ", $acc->getBalance(), "\\n";','try {','    $acc->deposit(-10);','} catch (InvalidArgumentException $e) {','    echo "مرفوض: ", $e->getMessage(), "\\n";','}')),
  ('getter وsetter',C('<?php','class Temperature {','    public function __construct(private float $celsius = 0) {}','','    public function getCelsius(): float {','        return $this->celsius;','    }','','    public function setCelsius(float $value): void {','        if ($value < -273.15) {','            throw new InvalidArgumentException("أقل من الصفر المطلق");','        }','        $this->celsius = $value;','    }','','    public function fahrenheit(): float {','        return $this->celsius * 9 / 5 + 32;','    }','}','','$t = new Temperature(30);','echo $t->getCelsius(), "°م = ", $t->fahrenheit(), "°ف\\n";','$t->setCelsius(5);','echo $t->getCelsius(), "°م = ", $t->fahrenheit(), "°ف\\n";'))],
 [('استخدام public لكل حاجة','أي كود يقدر يعدل البيانات بدون تحقق.'),
  ('نسيان return في getter','الدالة هترجع null.')],
 'اعمل كلاس Wallet برصيد private وإيداع وسحب وتحقق.',
 '<?php\n// اكتب هنا',
 C('<?php','class Wallet {','    private float $balance;','','    public function __construct(float $initial) {','        if ($initial < 0) throw new InvalidArgumentException("رصيد سالب");','        $this->balance = $initial;','    }','','    public function deposit(float $a): void {','        if ($a <= 0) throw new InvalidArgumentException("مبلغ غلط");','        $this->balance += $a;','    }','','    public function withdraw(float $a): bool {','        if ($a > $this->balance) return false;','        $this->balance -= $a;','        return true;','    }','','    public function getBalance(): float { return $this->balance; }','}','','$w = new Wallet(500);','$w->deposit(250);','echo "الرصيد: ", $w->getBalance(), "\\n";','var_dump($w->withdraw(1000));','echo "الرصيد: ", $w->getBalance(), "\\n";'),
 [q('الخاصية الخاصة بـ؟',['private','public','protected','readonly'],0,'private.'),q('قراءة قيمة خاصة بـ؟',['getter','echo مباشر','print_r','var_dump'],0,'getter.'),q('readonly معناها؟',['بتتعين مرة واحدة','ثابتة للكل','مخفية','سريعة'],0,'بتتعين مرة.'),q('التحقق من المدخلات في؟',['setter','المنشئ بس','main','echo'],0,'setter.')],
 ['private للحماية.','getter/setter للتحكم.','readonly للثوابت.'],
 'اعمل كلاس Rectangle بخصائص private وgetter للمساحة والمحيط.',['يستخدم private.','يكتب getters.','يطبع النتائج.'],30)

L['php_l15']=mk('الوراثة',
 'الوراثة بتخلي كلاس ياخد سلوك كلاس تاني ويضيف عليه. abstract بتجبر الأبناء يطبقوا دوال معينة.',
 'class Dog extends Animal. parent::__construct() لنداء منشئ الأب. override للدوال (PHP بتسمح من غير كلمة لكن @override غير موجودة، بنكتب نفس الاسم). abstract class مينفعش new منها، abstract function من غير جسم. final تمنع الوراثة أو الإعادة.',
 [('extends','وراثة.'),('parent','الأب.'),('override','إعادة تعريف.'),('abstract','غير مكتمل.'),('final','ممنوع التغيير.')],
 ['اعمل كلاس أب.','ورّث منه.','استخدم parent.','جرب abstract.'],
 [('وراثة بسيطة',C('<?php','class Animal {','    public function __construct(protected string $name) {}','','    public function sound(): string {','        return "...";','    }','','    public function introduce(): string {','        return "{$this->name} بيقول " . $this->sound();','    }','}','','class Dog extends Animal {','    public function sound(): string {','        return "هوهو";','    }','}','','class Cat extends Animal {','    public function sound(): string {','        return "مياو";','    }','}','','foreach ([new Dog("ريكس"), new Cat("لوسي")] as $pet) {','    echo $pet->introduce(), "\\n";','}')),
  ('abstract وparent',C('<?php','abstract class Shape {','    public function __construct(protected string $name) {}','','    abstract public function area(): float;','','    public function describe(): string {','        return "{$this->name} بمساحة " . number_format($this->area(), 2);','    }','}','','class Circle extends Shape {','    public function __construct(private float $r) {','        parent::__construct("دايرة");','    }','','    public function area(): float {','        return 3.14159 * $this->r ** 2;','    }','}','','class Rect extends Shape {','    public function __construct(private float $w, private float $h) {','        parent::__construct("مستطيل");','    }','','    public function area(): float {','        return $this->w * $this->h;','    }','}','','$shapes = [new Circle(2), new Rect(3, 4)];','$total = 0;','foreach ($shapes as $s) {','    echo $s->describe(), "\\n";','    $total += $s->area();','}','echo "المجموع: ", number_format($total, 2), "\\n";'))],
 [('نسيان parent::__construct','خصائص الأب مش هتتعين.'),
  ('محاولة new من abstract','ممنوع. اعمل كلاس بيورث.')],
 'اعمل abstract class Vehicle وفيه move، وورّث Car وBike واطبع حركة كل واحد.',
 '<?php\n// اكتب هنا',
 C('<?php','abstract class Vehicle {','    public function __construct(protected string $name) {}','    abstract public function move(): string;','    public function getName(): string { return $this->name; }','}','','class Car extends Vehicle {','    public function move(): string { return "بتمشي على 4 عجلات"; }','}','','class Bike extends Vehicle {','    public function move(): string { return "بتمشي على عجلتين"; }','}','','foreach ([new Car("عربية"), new Bike("عجلة")] as $v) {','    echo $v->getName(), ": ", $v->move(), "\\n";','}'),
 [q('الوراثة بـ؟',['extends','implements',':','with'],0,'extends.'),q('منشئ الأب بـ؟',['parent::__construct','super','base','self'],0,'parent::__construct.'),q('abstract يعني؟',['مش كامل ولازم وراثة','سريع','ثابت','خاص'],0,'غير مكتمل.'),q('منع الوراثة بـ؟',['final','const','static','sealed'],0,'final.')],
 ['extends للوراثة.','parent للأب.','abstract للعقود.'],
 'اعمل abstract class Account وفيه deposit وwithdraw، وورّث Savings وCurrent.',['يستخدم abstract.','يستخدم parent.','يلف على كائنات.'],30)
