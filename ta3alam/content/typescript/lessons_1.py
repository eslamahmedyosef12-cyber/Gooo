# -*- coding: utf-8 -*-
import importlib.util as _u, os as _o
_s=_u.spec_from_file_location('h1',_o.path.join(_o.path.dirname(__file__),'..','html','lessons_1.py'));_m=_u.module_from_spec(_s);_s.loader.exec_module(_m)
_mk=_m.mk;mk=lambda *a,**k:_mk(*a[:6],{},*a[6:],**k)
def q(a,b,i,e): return (a,b,i,e)
L={}
L['typescript_l1']=mk('إيه هو TypeScript والأنواع الأساسية',
 "TypeScript هي JavaScript + أنواع بيانات. بتكتشف أخطاء كتير وإنت بتكتب، قبل ما الكود يشتغل.",
 "بنكتب نوع المتغير بعد اسمه: let age: number. الأنواع الأساسية: number وstring وboolean. TypeScript بتستنتج النوع لوحدها (Type Inference) لو حطيت قيمة. لو حاولت تحط قيمة من نوع تاني بتطلع غلطة.",
 [("Type annotation","كتابة النوع صراحة بعد النقطتين."),("Type inference","استنتاج النوع تلقائيًا."),("any","نوع بيعطل الفحص، تجنبه.")],
 ["اكتب متغير بنوع.","جرب تغيير القيمة لنوع تاني (هتطلع غلطة).","اترك الاستنتاج يشتغل لما النوع واضح."],
 [("أنواع أساسية","const userName: string = 'Sara';\nlet age: number = 20;\nconst isStudent: boolean = true;\nlet score = 95; // TypeScript تستنتج number\nscore = score + 5;\nconsole.log(`${userName} عمرها ${age}، الدرجة ${score}، طالبة؟ ${isStudent}`);")],
 [("نسيان النوع على متغير فاضي","let x; بيبقى any. اكتب let x: number;"),("استخدام any لكل حاجة","بتضيع فايدة TypeScript.")],
 "عرّف متغير price من نوع number وtitle من نوع string واطبع جملة فيهم.",
 "// اكتب هنا\n",
 "const title: string = 'كتاب';\nconst price: number = 120;\nconsole.log(`${title} سعره ${price} جنيه`);",
 [q("إزاي نكتب نوع متغير؟",["let a: number","let a(number)","number let a","let a = <number>"],0,"بعد النقطتين."),q("TypeScript بتكتشف الأخطاء؟",["وقت الكتابة قبل التشغيل","بعد النشر فقط","أبدًا","في المتصفح فقط"],0,"فحص مبكر."),q("any معناها؟",["أي نوع بدون فحص","رقم","نص","ثابت"],0,"تعطّل الفحص."),q("let n = 5 النوع المستنتج؟",["number","string","any","boolean"],0,"number.")],
 ["TS = JS + أنواع.","الاستنتاج بيوفر كتابة.","تجنب any."],
 "عرّف 3 متغيرات بأنواع مختلفة واطبعها.",
 ["تكتب أنواع.","تفهم الاستنتاج.","تتجنب any."])
L['typescript_l2']=mk('الدوال والأنواع',
 "الدوال هي أكتر مكان بتفيدك فيه الأنواع: بتعرف تقبل إيه وترجع إيه.",
 "نكتب نوع كل باراميتر ونوع الإرجاع: function add(a: number, b: number): number. الباراميتر الاختياري بعلامة ?، والقيمة الافتراضية بـ =. void يعني الدالة مابترجعش حاجة.",
 [("Parameter type","نوع المدخل."),("Return type","نوع الناتج."),("Optional ?","باراميتر ممكن يتحذف.")],
 ["اكتب نوع كل باراميتر.","اكتب نوع الإرجاع.","جرب باراميتر اختياري."],
 [("دوال بأنواع","function add(a: number, b: number): number {\n  return a + b;\n}\nfunction greet(name: string, title?: string): string {\n  return title ? `${title} ${name}` : `أهلاً ${name}`;\n}\nfunction log(msg: string): void {\n  console.log(msg);\n}\nconst double = (n: number): number => n * 2;\nlog(String(add(2, 3)));\nlog(greet('سارة'));\nlog(greet('أحمد', 'د.'));\nlog(String(double(21)));")],
 [("نسيان نوع الإرجاع","اكتبه علشان تكتشف return ناقص."),("تمرير نص لباراميتر رقم","هتظهر غلطة وقت الكتابة.")],
 "اكتب دالة area(width: number, height: number): number وارجع المساحة، واطبعها.",
 "",
 "function area(width: number, height: number): number {\n  return width * height;\n}\nconsole.log(area(4, 5));",
 [q("نوع الإرجاع بيتكتب؟",["بعد الأقواس بنقطتين","قبل function","جوه الجسم","مش بيتكتب"],0,"(): type."),q("باراميتر اختياري؟",["name?: string","name: string?","?name","optional name"],0,"علامة ?."),q("void؟",["مفيش قيمة راجعة","رقم","نص","خطأ"],0,"بدون return."),q("دالة سهمية بنوع؟",["(n: number): number => n*2","n => number","number => n","fn(n)"],0,"أنواع ثم =>.")],
 ["أنواع المدخلات والمخرجات.","? للاختياري.","void لبدون إرجاع."],
 "اكتب 3 دوال حسابية بأنواع كاملة.",
 ["تكتب دوال بأنواع.","تستخدم ? وvoid.","تفهم الإرجاع."])
L['typescript_l3']=mk('الكائنات وinterface وtype',
 "البيانات الحقيقية غالبًا كائنات: مستخدم، منتج، طلب. interface بتوصف شكل الكائن.",
 "interface User { name: string; age: number; email?: string } بتحدد الشكل. readonly لخاصية ما تتغيرش. type بتعمل اسم لأي نوع (نوع مركب، union). الفرق العملي: interface للكائنات وقابلة للتوسعة بـ extends، وtype أشمل.",
 [("interface","وصف شكل كائن."),("readonly","خاصية للقراءة فقط."),("extends","وراثة شكل.")],
 ["عرّف interface.","اعمل كائن يطابقه.","وسّع interface بـ extends."],
 [("interface وextends","interface User {\n  readonly id: number;\n  name: string;\n  email?: string;\n}\ninterface Admin extends User {\n  permissions: string[];\n}\nconst u: User = { id: 1, name: 'سارة' };\nconst a: Admin = { id: 2, name: 'كريم', email: 'k@x.com', permissions: ['delete', 'edit'] };\nfunction describe(user: User): string {\n  return `#${user.id} ${user.name}${user.email ? ' <' + user.email + '>' : ''}`;\n}\nconsole.log(describe(u));\nconsole.log(describe(a), a.permissions.join(','));")],
 [("كائن ناقص خاصية","TypeScript هتنبهك."),("تعديل readonly","غير مسموح.")],
 "اعمل interface Product فيه name وprice واكتب دالة تطبع المنتج.",
 "",
 "interface Product {\n  name: string;\n  price: number;\n}\nfunction show(p: Product): string {\n  return `${p.name}: ${p.price}`;\n}\nconsole.log(show({ name: 'قلم', price: 5 }));",
 [q("interface بتوصف؟",["شكل الكائن","دالة فقط","حلقة","متغير"],0,"الشكل."),q("خاصية اختيارية؟",["email?: string","email: ?string","?email","optional"],0,"?."),q("readonly؟",["للقراءة فقط","للكتابة","مخفية","ثابتة بالكامل"],0,"لا تتغير."),q("للوراثة؟",["extends","implements فقط","inherits","from"],0,"extends.")],
 ["interface للأشكال.","? للاختياري وreadonly للثابت.","extends للتوسعة."],
 "صمم interface لطلب شراء (Order) فيه منتجات وإجمالي.",
 ["تصف كائنات.","تستخدم extends.","تفهم الاختياري."])
