# -*- coding: utf-8 -*-
L = {}

L['python_m6_l1'] = dict(
 minutes=30,
 objectives=["تفهم يعني إيه class و object.","تنشئ class بسيط وتصنع منه أكتر من object.","تفرّق بين الخاصية والدالة."],
 intro="لما برنامجك يكبر، بتحتاج تمثّل حاجات من الواقع: طالب، حساب بنك، منتج. الـ class هو القالب، والـ object هو نسخة حقيقية منه.",
 concept="الـ class زي رسم هندسي لبيت، والـ object هو البيت اللي اتبنى منه. كل object ليه بياناته (خصائص) وسلوكه (دوال جوه الـ class بنسميها methods).",
 terms=[("Class","قالب لتعريف نوع جديد."),("Object","نسخة من class."),("Method","دالة جوه class.")],
 steps=["اكتب class واسمه بحرف كبير.","اكتب method جواه.","اعمل object ونادي الـ method."],
 examples=[("أول class","class Dog:\n    def bark(self):\n        print('هو هو!')\n\nd = Dog()\nd.bark()"),("اتنين objects من نفس الـ class","class Counter:\n    def __init__(self):\n        self.value = 0\n    def add(self):\n        self.value += 1\n\na = Counter()\nb = Counter()\na.add(); a.add(); b.add()\nprint(a.value, b.value)")],
 mistakes=[("نسيان self في تعريف الـ method","أول معامل في أي method لازم يكون self."),("كتابة اسم class بحرف صغير","الاتفاق إن أسماء الـ class بتبدأ بحرف كبير.")],
 task="اعمل class اسمه Light فيه method اسمها turn_on بتطبع 'النور اشتغل'، واعمل object وناديها.",
 starter="class Light:\n    pass\n",
 solution="class Light:\n    def turn_on(self):\n        print('النور اشتغل')\n\nlamp = Light()\nlamp.turn_on()",
 quiz=[("الـ object هو؟",["قالب","نسخة من class","دالة","ملف"],1,"object نسخة فعلية من class."),
       ("إيه معنى self؟",["اسم الملف","الـ object اللي بينادي الـ method","نوع بيانات","مكتبة"],1,"self بيشير للـ object الحالي."),
       ("method هي؟",["متغير","دالة جوه class","ملف","حلقة"],1,"method دالة تابعة لـ class."),
       ("أسماء الـ class بتبدأ بحرف؟",["صغير","كبير","رقم","_"],1,"بالاتفاق، حرف كبير.")],
 summary=["class قالب و object نسخة.","method دالة جوه class.","self بيمثل الـ object."],
 homework="اعمل class لـ Student واعمل منه 3 objects."
)

L['python_m6_l2'] = dict(
 minutes=30,
 objectives=["تستخدم __init__ لتخزين الخصائص.","تكتب methods بتغيّر حالة الـ object.","تستخدم __str__ لطباعة جميلة."],
 intro="كل حساب بنك له رصيد وصاحب. __init__ بتتنفذ تلقائيًا أول ما تعمل object، وبتحط فيها البيانات الابتدائية.",
 concept="في __init__ بنكتب self.name = name علشان نخزن الخاصية في الـ object. الـ methods بتقرا وتعدّل self.xxx. __str__ بترجع نص يظهر لما تطبع الـ object.",
 terms=[("__init__","دالة الإنشاء."),("Attribute (خاصية)","متغير تابع للـ object."),("__str__","تحدد شكل طباعة الـ object.")],
 steps=["عرّف __init__ بالمعاملات.","خزن كل معامل في self.","اكتب methods بتستخدمهم."],
 examples=[("حساب بنكي","class Account:\n    def __init__(self, owner, balance=0):\n        self.owner = owner\n        self.balance = balance\n\n    def deposit(self, amount):\n        self.balance += amount\n\n    def withdraw(self, amount):\n        if amount > self.balance:\n            print('الرصيد لا يكفي')\n        else:\n            self.balance -= amount\n\n    def __str__(self):\n        return f'{self.owner}: {self.balance}'\n\nacc = Account('Ali', 100)\nacc.deposit(50)\nacc.withdraw(500)\nacc.withdraw(30)\nprint(acc)")],
 mistakes=[("نسيان self قبل اسم الخاصية","هيتحول لمتغير محلي ويضيع."),("اسم __init__ غلط (init)","لازم underscoreين قبل وبعد.")],
 task="اعمل class Product فيه name و price، و method اسمها discount(percent) بترجع السعر بعد الخصم.",
 starter="class Product:\n    pass\n",
 solution="class Product:\n    def __init__(self, name, price):\n        self.name = name\n        self.price = price\n\n    def discount(self, percent):\n        return self.price * (1 - percent / 100)\n\np = Product('Book', 200)\nprint(p.discount(10))",
 quiz=[("إمتى بتتنفذ __init__؟",["لما تطبع","لما تعمل object","لما تقفل","أبدًا"],1,"تلقائيًا عند إنشاء الـ object."),
       ("إزاي نخزن الخاصية؟",["name = x","self.name = x","this.name = x","object.name"],1,"self.name = x."),
       ("__str__ بتفيد في؟",["الحساب","شكل الطباعة","الحذف","الملفات"],1,"تحدد نص الطباعة."),
       ("كل object ليه خصائصه؟",["لأ","أيوه مستقلة","مشتركة","حسب الجهاز"],1,"كل object ليه نسخته.")],
 summary=["__init__ للإعداد.","self.x لتخزين الخصائص.","__str__ للطباعة."],
 homework="اعمل class لكتاب فيه عنوان ومؤلف وعدد صفحات و method بتقول هل هو كتاب طويل (> 300)."
)

L['python_m6_l3'] = dict(
 minutes=30,
 objectives=["تستخدم الوراثة.","تستعمل super().","تعرف إمتى التركيب أحسن من الوراثة."],
 intro="الوراثة بتخلي class جديد ياخد كل مميزات class قديم وتضيف عليه. التركيب معناه إن object يحتوي object تاني.",
 concept="class Child(Parent) بيرث كل الخصائص والـ methods. super() بتنادي الـ Parent. استخدم الوراثة لعلاقة 'هو نوع من' (القطة نوع من الحيوان). استخدم التركيب لعلاقة 'عنده' (السيارة عندها محرك).",
 terms=[("Inheritance","الوراثة."),("super()","نداء الـ class الأب."),("Composition","التركيب.")],
 steps=["اكتب class الأب.","اكتب class الابن بين قوسين اسم الأب.","استخدم super() في __init__."],
 examples=[("وراثة","class Animal:\n    def __init__(self, name):\n        self.name = name\n    def speak(self):\n        return '...'\n\nclass Cat(Animal):\n    def speak(self):\n        return 'مياو'\n\nclass Dog(Animal):\n    def speak(self):\n        return 'هو هو'\n\nfor a in [Cat('Mimi'), Dog('Rex')]:\n    print(a.name, a.speak())"),("التركيب","class Engine:\n    def start(self):\n        return 'المحرك اشتغل'\n\nclass Car:\n    def __init__(self):\n        self.engine = Engine()\n    def start(self):\n        return self.engine.start()\n\nprint(Car().start())")],
 mistakes=[("وراثة لمجرد إعادة الاستخدام من غير علاقة 'هو نوع'","استخدم التركيب."),("نسيان super().__init__ لو الأب ليه __init__","الخصائص بتاع الأب مش هتتعرّف.")],
 task="اعمل class Shape فيه method area بترجع 0، و class Square يرث منه ويحسب المساحة. اختبره بضلع 4.",
 starter="class Shape:\n    pass\n",
 solution="class Shape:\n    def area(self):\n        return 0\n\nclass Square(Shape):\n    def __init__(self, side):\n        self.side = side\n    def area(self):\n        return self.side ** 2\n\nprint(Square(4).area())",
 quiz=[("class B(A) معناها؟",["A يرث B","B يرث A","مفيش علاقة","B نسخة A"],1,"B ابن A."),
       ("القطة والحيوان علاقة؟",["تركيب","وراثة","لا شيء","دالة"],1,"القطة نوع من الحيوان."),
       ("السيارة والمحرك؟",["وراثة","تركيب","نفس الشيء","خطأ"],1,"السيارة عندها محرك."),
       ("super() بتعمل؟",["بتحذف","بتنادي الأب","بتنشئ ملف","بتقفل"],1,"super تنادي الـ class الأب.")],
 summary=["الوراثة 'هو نوع من'.","التركيب 'عنده'.","super() لنداء الأب."],
 homework="صمم class لـ Vehicle واعمل منه Car و Bike بسلوك مختلف."
)

L['python_m6_l4'] = dict(
 minutes=45,
 objectives=["تبني مشروع مهام كامل بـ classes.","تضيف حفظ في ملف JSON.","تكتب اختبارات بسيطة بـ assert."],
 intro="المشروع ده بيجمع كل اللي اتعلمته: class و dict و list و ملفات وأخطاء. هنبني مدير مهام يحفظ بياناته ويرجعها تاني.",
 concept="الفكرة: class Task (عنوان وحالة)، و class TaskManager (قائمة مهام + حفظ + تحميل). البيانات بتتحفظ بصيغة JSON لأنها نص منظم وسهل القراءة. الاختبارات بـ assert بتأكد إن الكود شغال بعد أي تعديل.",
 terms=[("JSON","صيغة نصية لتخزين البيانات المنظمة."),("assert","اختبار بيفشل لو الشرط غلط."),("Persistence","حفظ البيانات بعد إغلاق البرنامج.")],
 steps=["صمم الـ classes على ورقة.","اكتب الإضافة والإكمال والحذف.","اكتب save و load.","اختبر بـ assert."],
 examples=[("مدير المهام كامل","import json\n\nclass Task:\n    def __init__(self, title, done=False):\n        self.title = title\n        self.done = done\n\n    def to_dict(self):\n        return {'title': self.title, 'done': self.done}\n\nclass TaskManager:\n    def __init__(self):\n        self.tasks = []\n\n    def add(self, title):\n        self.tasks.append(Task(title))\n\n    def complete(self, index):\n        self.tasks[index].done = True\n\n    def remove(self, index):\n        del self.tasks[index]\n\n    def summary(self):\n        done = sum(1 for t in self.tasks if t.done)\n        return f'{done} من {len(self.tasks)} مكتملة'\n\n    def save(self, path):\n        with open(path, 'w', encoding='utf-8') as f:\n            json.dump([t.to_dict() for t in self.tasks], f, ensure_ascii=False)\n\n    def load(self, path):\n        with open(path, encoding='utf-8') as f:\n            self.tasks = [Task(**d) for d in json.load(f)]\n\nm = TaskManager()\nm.add('ذاكر Python')\nm.add('رياضة')\nm.add('اقرا كتاب')\nm.complete(0)\nm.remove(2)\nprint(m.summary())\nm.save('tasks.json')\nm2 = TaskManager()\nm2.load('tasks.json')\nprint([t.title for t in m2.tasks])\nassert m2.tasks[0].done is True\nassert len(m2.tasks) == 2\nprint('كل الاختبارات نجحت')"),("مشروع ثاني: سجل مصروفات","from collections import defaultdict\n\nexpenses = [\n    ('طعام', 120), ('مواصلات', 40), ('طعام', 80), ('ترفيه', 150), ('مواصلات', 25),\n]\ntotals = defaultdict(int)\nfor category, amount in expenses:\n    totals[category] += amount\n\nfor category, total in sorted(totals.items(), key=lambda x: -x[1]):\n    print(category, total)\nprint('الإجمالي', sum(totals.values()))")],
 mistakes=[("حفظ كل شيء في ملف واحد كبير من غير تنظيم","قسّم الكود لـ classes ودوال."),("عدم اختبار بعد التعديل","شغّل assert بعد كل تغيير.")],
 task="زوّد method اسمها pending() على TaskManager ترجع عناوين المهام غير المكتملة، واختبرها.",
 starter="# انسخ مشروع مدير المهام من المثال الأول وزوّد pending()\n",
 solution="class Task:\n    def __init__(self, title, done=False):\n        self.title = title\n        self.done = done\n\nclass TaskManager:\n    def __init__(self):\n        self.tasks = []\n    def add(self, title):\n        self.tasks.append(Task(title))\n    def pending(self):\n        return [t.title for t in self.tasks if not t.done]\n\nm = TaskManager()\nm.add('a'); m.add('b')\nm.tasks[0].done = True\nprint(m.pending())\nassert m.pending() == ['b']",
 quiz=[("ليه نستخدم JSON؟",["بيحذف الملفات","نص منظم سهل الحفظ والقراءة","أسرع من الرام","بيشفر"],1,"JSON صيغة منظمة."),
       ("assert بتعمل إيه لو الشرط غلط؟",["بتطبع","بتطلع AssertionError","بتتجاهل","بتصلح"],1,"بتفشل وتكشف الخطأ."),
       ("إيه فايدة تقسيم الكود لـ classes؟",["مفيش","تنظيم وسهولة تعديل","أبطأ","أطول"],1,"التنظيم."),
       ("الـ persistence معناها؟",["حذف","حفظ البيانات بعد إغلاق البرنامج","سرعة","شبكة"],1,"الحفظ الدائم.")],
 summary=["classes + ملفات + اختبارات = مشروع حقيقي.","JSON لحفظ البيانات.","assert لحماية الكود من الأخطاء."],
 homework="ضيف على سجل المصروفات حفظ في ملف وتحميل منه، واختبره بـ assert."
)
