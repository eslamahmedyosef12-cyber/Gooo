# -*- coding: utf-8 -*-
L = {}

L['python_m5_l1'] = dict(
 minutes=30,
 objectives=["تعرّف دالة بـ def وتناديها.","تستخدم معاملات وقيم افتراضية.","تفهم ليه الدوال بتقلل التكرار."],
 intro="الدالة هي قطعة كود ليها اسم بتكتبها مرة وتستخدمها كذا مرة. بدل ما تنسخ نفس الكود 5 مرات، بتناديه 5 مرات.",
 concept="الشكل: def name(parameters): ثم الجسم بمسافة. المعاملات هي المدخلات. القيمة الافتراضية بتتكتب name='x'. ولازم تنادي الدالة بـ name() علشان تتنفذ، التعريف لوحده مابينفذش حاجة.",
 terms=[("def","كلمة بتعرّف دالة."),("Parameter (معامل)","اسم المدخل جوه تعريف الدالة."),("Argument (قيمة)","القيمة اللي بتبعتها وقت النداء.")],
 steps=["اكتب def واسم الدالة والمعاملات.","اكتب الجسم بمسافة.","نادي الدالة بقيم مختلفة."],
 examples=[("أول دالة","def greet(name):\n    print(f'اهلا يا {name}')\n\ngreet('Ali')\ngreet('Sara')"),("قيمة افتراضية","def power(base, exp=2):\n    print(base ** exp)\n\npower(5)\npower(2, 10)"),("معاملات بالاسم","def intro(name, city):\n    print(name, 'من', city)\n\nintro(city='Cairo', name='Omar')")],
 mistakes=[("تعريف الدالة من غير ما تناديها","الدالة مش هتتنفذ لحد ما تكتب اسمها وقوسين."),("نسيان معامل وقت النداء: greet()","بيطلع TypeError. ابعت كل المعاملات المطلوبة أو حط قيمة افتراضية.")],
 task="اكتب دالة square(n) تطبع مربع الرقم، وناديها على 4 و9.",
 starter="def square(n):\n    pass\n",
 solution="def square(n):\n    print(n * n)\n\nsquare(4)\nsquare(9)",
 quiz=[("إيه الكلمة اللي بتعرّف دالة؟",["func","def","function","define"],1,"def بتعرّف الدالة في Python."),
       ("إيه ناتج: def f(x=3): print(x) ثم f()؟",["خطأ","3","None","x"],1,"القيمة الافتراضية 3."),
       ("تعريف الدالة بس من غير نداء بيعمل؟",["بينفذها","مفيش حاجة","خطأ","بيطبعها"],1,"لازم تناديها."),
       ("المعامل هو؟",["القيمة اللي بتبعتها","الاسم في التعريف","نوع الدالة","اسم الملف"],1,"المعامل اسم، والقيمة المبعوتة اسمها argument.")],
 summary=["def لتعريف الدالة.","نادي الدالة علشان تتنفذ.","القيم الافتراضية بتسهّل الاستخدام."],
 homework="اكتب 3 دوال صغيرة: ترحيب، جمع رقمين، وطباعة جدول ضرب رقم."
)

L['python_m5_l2'] = dict(
 minutes=30,
 objectives=["ترجع قيمة بـ return.","تفرّق بين print و return.","تفهم المتغير المحلي والعام."],
 intro="الدالة المفيدة ترجّع نتيجة تستخدمها في باقي البرنامج، مش بس تطبعها.",
 concept="return بترجع قيمة وبتوقف الدالة. print بتعرض بس. المتغير اللي بتعرّفه جوه الدالة محلي ومش موجود بره. لو الدالة مفيهاش return بترجع None.",
 terms=[("return","إرجاع قيمة من الدالة."),("Local variable","متغير داخل الدالة بس."),("None","قيمة معناها مفيش قيمة.")],
 steps=["احسب النتيجة جوه الدالة.","استخدم return.","خزّن الناتج في متغير بره."],
 examples=[("return","def add(a, b):\n    return a + b\n\nresult = add(3, 4)\nprint(result * 2)"),("print مش return","def f():\n    print('hi')\n\nx = f()\nprint(x)"),("المتغير المحلي","def f():\n    inner = 5\n    return inner\n\nprint(f())\ntry:\n    print(inner)\nexcept NameError:\n    print('inner مش موجود بره الدالة')"),("إرجاع أكتر من قيمة","def stats(nums):\n    return min(nums), max(nums)\n\nlow, high = stats([4, 9, 1])\nprint(low, high)")],
 mistakes=[("استخدام print بدل return ثم محاولة استخدام الناتج","الناتج هيبقى None. استخدم return."),("كتابة كود بعد return","اللي بعد return مش بيتنفذ.")],
 task="اكتب دالة is_even(n) ترجع True لو الرقم زوجي. اختبرها على 4 و7.",
 starter="def is_even(n):\n    pass\n",
 solution="def is_even(n):\n    return n % 2 == 0\n\nprint(is_even(4))\nprint(is_even(7))",
 quiz=[("إيه اللي بترجعه دالة من غير return؟",["0","None","''","خطأ"],1,"None."),
       ("الفرق بين print و return؟",["مفيش","print تعرض و return ترجع قيمة","return تعرض","print ترجع"],1,"return بتدّيك قيمة تكمل بيها."),
       ("متغير معرّف جوه دالة بيشوفه؟",["كل البرنامج","الدالة بس","مفيش حد","ملف تاني"],1,"محلي."),
       ("إيه اللي بيحصل للكود بعد return؟",["بيتنفذ","مش بيتنفذ","بيتكرر","خطأ"],1,"الدالة بتنتهي.")],
 summary=["return بترجع قيمة وتنهي الدالة.","print للعرض فقط.","المتغيرات المحلية جوه الدالة بس."],
 homework="اكتب دالة تحسب الضريبة 14% وترجع السعر النهائي، واستخدمها على 3 أسعار."
)

L['python_m5_l3'] = dict(
 minutes=30,
 objectives=["تكتب وتقرا ملف نصي.","تستخدم with علشان يتقفل الملف.","تعالج ملف سطر سطر."],
 intro="البرنامج بيخلص وكل بياناته بتضيع. الملفات بتخليك تحفظ البيانات وتقراها بعدين.",
 concept="open(name, mode) بتفتح الملف: 'w' للكتابة (بتمسح القديم)، 'a' للإضافة، 'r' للقراءة. with open(...) as f بتقفل الملف لوحدها. استخدم encoding='utf-8' للعربي.",
 terms=[("mode","طريقة فتح الملف: r و w و a."),("with","كتلة بتقفل الملف تلقائيًا."),("encoding","ترميز النص، utf-8 للعربي.")],
 steps=["افتح الملف بـ with.","اكتب أو اقرا.","اتأكد من encoding='utf-8'."],
 examples=[("كتابة وقراءة","with open('notes.txt', 'w', encoding='utf-8') as f:\n    f.write('سطر 1\\n')\n    f.write('سطر 2\\n')\n\nwith open('notes.txt', 'r', encoding='utf-8') as f:\n    print(f.read())"),("القراءة سطر سطر","with open('nums.txt', 'w') as f:\n    f.write('10\\n20\\n30\\n')\ntotal = 0\nwith open('nums.txt') as f:\n    for line in f:\n        total += int(line)\nprint(total)"),("الإضافة","with open('log.txt', 'w') as f:\n    f.write('a\\n')\nwith open('log.txt', 'a') as f:\n    f.write('b\\n')\nwith open('log.txt') as f:\n    print(f.read().split())")],
 mistakes=[("فتح بـ 'w' بيمسح الملف","استخدم 'a' لو عايز تضيف."),("نسيان encoding مع العربي","ضيف encoding='utf-8'.")],
 task="اكتب 3 أسماء في ملف names.txt (سطر لكل اسم) ثم اقرا الملف واطبع عدد الأسماء.",
 starter="",
 solution="with open('names.txt', 'w', encoding='utf-8') as f:\n    f.write('Ali\\nSara\\nOmar\\n')\nwith open('names.txt', encoding='utf-8') as f:\n    print(len(f.read().split()))",
 quiz=[("إيه mode اللي بيضيف من غير مسح؟",["r","w","a","x"],2,"a للإضافة."),
       ("ليه نستخدم with؟",["أسرع","بيقفل الملف لوحده","بيشفر","بيحفظ نسخة"],1,"with بتضمن إغلاق الملف."),
       ("ماذا يفعل mode 'w' لملف موجود؟",["يضيف","يمسح المحتوى القديم","يقرا","يرفض"],1,"w بتكتب من الأول."),
       ("لقراءة ملف عربي نضيف؟",["encoding='utf-8'","lang='ar'","mode='ar'","font"],0,"utf-8.")],
 summary=["with open بتقفل الملف.","w تمسح و a تضيف و r تقرا.","utf-8 للعربي."],
 homework="اعمل برنامج يحفظ 5 مهام في ملف ثم يقراها ويطبعها مرقمة."
)

L['python_m5_l4'] = dict(
 minutes=30,
 objectives=["تستخدم try و except.","تعالج أخطاء متوقعة بشكل آمن.","تنظم الكود في دوال وملف واحد واضح."],
 intro="المستخدم ممكن يدخل حاجة غلط، والملف ممكن مايبقاش موجود. البرنامج الجيد مابيقعش، بيقول للمستخدم إيه حصل.",
 concept="الكود اللي ممكن يفشل بنحطه في try، وبعده except بنوع الخطأ المتوقع. finally بتتنفذ في كل الأحوال. ماتستخدمش except فاضية من غير نوع علشان ماتخبيش أخطاء حقيقية.",
 terms=[("Exception","خطأ بيحصل وقت التشغيل."),("try/except","التقاط الخطأ والتعامل معاه."),("finally","كتلة بتتنفذ دايمًا.")],
 steps=["حدد السطر اللي ممكن يفشل.","حطه في try.","اكتب except بالنوع المناسب ورسالة واضحة."],
 examples=[("تحويل آمن","def to_int(text):\n    try:\n        return int(text)\n    except ValueError:\n        return None\n\nprint(to_int('42'))\nprint(to_int('abc'))"),("ملف مش موجود","try:\n    open('nofile.txt').read()\nexcept FileNotFoundError:\n    print('الملف مش موجود')"),("finally","try:\n    x = 10 / 0\nexcept ZeroDivisionError:\n    print('مفيش قسمة على صفر')\nfinally:\n    print('خلصنا')")],
 mistakes=[("except: فاضية","بتخبي كل الأخطاء. حدد النوع."),("try كبيرة بتغطي برنامج كامل","حط في try السطر اللي ممكن يفشل بس.")],
 task="اكتب دالة safe_divide(a, b) ترجع النتيجة أو 'خطأ' لو b = 0.",
 starter="def safe_divide(a, b):\n    pass\n",
 solution="def safe_divide(a, b):\n    try:\n        return a / b\n    except ZeroDivisionError:\n        return 'خطأ'\n\nprint(safe_divide(10, 2))\nprint(safe_divide(1, 0))",
 quiz=[("إيه الخطأ اللي بيطلع من 10/0؟",["ValueError","ZeroDivisionError","NameError","KeyError"],1,"ZeroDivisionError."),
       ("إمتى بتتنفذ finally؟",["لما يحصل خطأ","لما مفيش خطأ","دايمًا","أبدًا"],2,"في كل الأحوال."),
       ("ليه نتجنب except فاضية؟",["بطيئة","بتخبي الأخطاء الحقيقية","غير مسموحة","بتمسح الملفات"],1,"محتاج تحدد النوع."),
       ("int('abc') بيطلع؟",["TypeError","ValueError","KeyError","IndexError"],1,"ValueError.")],
 summary=["try/except للأخطاء المتوقعة.","حدد نوع الخطأ.","finally للتنظيف."],
 homework="اكتب برنامج يقرا رقمين من النص ويقسمهم ويتعامل مع كل الأخطاء المحتملة."
)
