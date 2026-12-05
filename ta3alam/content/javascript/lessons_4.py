# -*- coding: utf-8 -*-
L = {}
L['javascript_l17'] = dict(title='الوعود و async/await والشبكة', minutes=35,
 objectives=["تفهم إن الكود مش بيتنفذ بالترتيب دايمًا.","تستخدم Promise و then.","تكتب async/await مع try/catch."],
 intro="لو الكود بيستنى حاجة بطيئة (سيرفر، ملف، مؤقت)، لازم تعرف تتعامل مع الانتظار من غير ما تجمّد البرنامج. ده اسمه البرمجة غير المتزامنة.",
 concept="Promise (تُقرأ: بروميس) معناها (وعد): عملية هتخلص بعدين، وليها حالتين: نجحت resolve أو فشلت reject. then بتتنفذ عند النجاح، catch عند الفشل. async قبل الدالة بيخليها ترجع Promise دايمًا، و await جواها بيوقف تنفيذ الدالة دي بس لحد ما الوعد يخلص. النداء لسيرفر بيتم بـ fetch (تُقرأ: فيتش) ونتيجتها بتحتاج await مرتين: واحدة للرد، وواحدة لتحويل الرد JSON.",
 terms=[("Promise","وعد بعملية هتخلص بعدين."),("resolve / reject","نجاح / فشل الوعد."),("async","تحويل الدالة لدالة بترجع Promise."),("await","انتظار نتيجة الوعد جوه دالة async."),("fetch","دالة جلب بيانات من الشبكة.")],
 steps=["لف العملية البطيئة في Promise.","تعامل مع النتيجة بـ then أو await.","استخدم try/catch مع await للفشل.","اطبع رسالة قبل وبعد عشان تشوف الترتيب."],
 examples=[("Promise بسيط", r"""const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
wait(10).then(() => console.log('خلص الانتظار'));
console.log('السطر ده بيتنفذ الأول');"""),
 ("async و await", r"""function fakeFetch(url) {
  return new Promise((resolve) => {
    setTimeout(() => resolve({ ok: true, json: () => Promise.resolve({ url, items: 3 }) }), 10);
  });
}
async function main() {
  const res = await fakeFetch('/api/cart');
  const data = await res.json();
  console.log('الرابط:', data.url);
  console.log('عدد العناصر:', data.items);
}
main();"""),
 ("التعامل مع الفشل", r"""async function load() {
  try {
    await Promise.reject(new Error('السيرفر وقع'));
  } catch (e) {
    console.log('فشل التحميل:', e.message);
  } finally {
    console.log('قفلنا التحميل');
  }
}
load();""")],
 mistakes=[("نسيان await فبتاخد Promise بدل البيانات","لو طبعت [object Promise] يبقى نسيت await."),("الاعتقاد إن await بيوقف البرنامج كله","await بيوقف الدالة اللي هو جواها بس، والباقي بيكمل.")],
 task="اكتب دالة async بتحاكي تحميل بيانات: ترجع بعد مهلة قصيرة كائن فيه اسم ودرجات، واطبع مجموع الدرجات، ولو حصل خطأ اطبعه.",
 starter="",
 solution=r"""const wait = (ms) => new Promise((r) => setTimeout(r, ms));
async function loadStudent() {
  await wait(10);
  return { name: 'Ali', grades: [10, 20, 30] };
}
async function main() {
  try {
    const s = await loadStudent();
    console.log(s.name, s.grades.reduce((a, b) => a + b, 0));
  } catch (e) {
    console.log('خطأ:', e.message);
  }
}
main();""",
 quiz=[("Promise معناها إيه؟",["عملية خلصت","وعد بعملية هتخلص بعدين","ملف","مصفوفة"],1,"وعد بمستقبل."),("await بتشتغل جوه إيه؟",["أي دالة","دالة async","الحلقة بس","الكلاس"],1,"دالة async."),("إيه اللي بيتنفذ الأول في مثال Promise؟",["then","console.log اللي بعدها","الاتنين مع بعض","مفيش حاجة"],1,"الكود المتزامن الأول."),("catch مع await بتعمل إيه؟",["بتتجاهل الخطأ","بتمسك الفشل","بتعيد المحاولة","بتطبع"],1,"بتمسك الفشل.")],
 summary=["Promise وعد بنتيجة مستقبلية.","async/await بيخلي الكود غير المتزامن مقروء.","try/catch مع await بتمسك الفشل."],
 homework="اعمل دالة بتجيب قائمة مهام من مصدر محاكى (Promise) وتطبع المهام المتبقية، مع معالجة فشل الشبكة برسالة عربي واضحة.")
L['javascript_l18'] = dict(title='التعامل مع صفحة الويب (DOM)', minutes=35,
 objectives=["تختار عناصر من الصفحة.","تغيّر النص وتضيف عناصر.","تقرأ قيم الفورمات."],
 intro="DOM اختصار (Document Object Model) ومعناها (نموذج مستند الصفحة): كل عنصر HTML بيتحول لكائن JavaScript تقدر تقرأه وتعدله. ده اللي بيخلي الصفحة تتفاعل.",
 concept="document.querySelector بتجيب أول عنصر مطابق لمحدد CSS، و querySelectorAll بتجيب كل المطابقين في قائمة. textContent بيقرأ أو يغيّر النص، و className بيغيّر الكلاس، و appendChild بيضيف عنصر جديد. input.value بتقرأ القيمة اللي المستخدم كتبها. الأمثلة هنا بتشتغل على DOM حقيقي لكن في بيئة اختبار مش في المتصفح، فالنتيجة الحقيقية بتظهر لما تجرب في محرر الصفحة جوه التطبيق.",
 terms=[("DOM","تمثيل الصفحة ككائنات."),("querySelector","اختيار أول عنصر بمحدد CSS."),("textContent","نص العنصر."),("appendChild","إضافة عنصر ابن."),("value","قيمة حقل الإدخال.")],
 steps=["حدد العنصر بمحدد واضح.","اقرأ أو غيّر textContent.","أنشئ عنصر جديد بـ createElement.","ضيفه للصفحة بـ appendChild."],
 examples=[("اختيار عناصر وقراءتها", r"""document.body.innerHTML = '<h1 id="title">أهلا</h1><ul><li>أ</li><li>ب</li></ul>';
const heading = document.querySelector('#title');
console.log(heading.textContent);
console.log(document.querySelectorAll('li').length);"""),
 ("إنشاء عنصر وإضافته", r"""const card = document.createElement('div');
card.className = 'card';
card.textContent = 'منتج جديد';
document.body.appendChild(card);
console.log(document.body.innerHTML);"""),
 ("قراءة قيم الفورم", r"""document.body.innerHTML = '<input id="name" value="Ali">';
const input = document.querySelector('#name');
console.log(input.value);
input.value = 'Sara';
console.log(document.querySelector('#name').value);""")],
 mistakes=[("تعديل الصفحة قبل ما تكون جاهزة","لو السكريبت في الهيدر لازم تستنى تحميل الصفحة (DOMContentLoaded)."),("استخدام innerHTML مع نص المستخدم","ده يفتح ثغرة XSS. استخدم textContent للنصوص.")],
 task="اعمل صفحة فيها قائمة فاضية وزرار. كل ضغطة على الزرار تضيف عنصر جديد للقائمة برقم متزايد.",
 starter="",
 solution=r"""const list = document.createElement('ul');
const btn = document.createElement('button');
btn.textContent = 'ضيف';
let n = 0;
btn.addEventListener('click', () => {
  n += 1;
  const li = document.createElement('li');
  li.textContent = 'عنصر ' + n;
  list.appendChild(li);
  console.log(list.children.length);
});
document.body.appendChild(btn);
document.body.appendChild(list);
btn.click();
btn.click();""",
 quiz=[("querySelector بترجع إيه؟",["كل العناصر","أول عنصر مطابق","نص","رقم"],1,"أول عنصر."),("textContent معناها؟",["نص العنصر","كلاس العنصر","رابط العنصر","لون العنصر"],0,"النص."),("appendChild بتعمل إيه؟",["تحذف","تضيف عنصر جوه عنصر","تنسخ الصفحة","تطبع"],1,"إضافة عنصر."),("ليه مانستخدمش innerHTML مع نص المستخدم؟",["بطيء","ثغرة XSS","مش مدعوم","بيغيّر اللون"],1,"خطر أمني.")],
 summary=["DOM بيمثل الصفحة ككائنات.","querySelector للاختيار و textContent للنص.","أنشئ عنصر ثم appendChild لإضافته."],
 homework="اعمل قائمة مهام كاملة: إضافة مهمة، شطب مهمة بالضغط عليها (كلاس done)، وعدّاد للمهام المتبقية، واطبع النتيجة في الكونسول.")
L['javascript_l19'] = dict(title='الأحداث والفورمات', minutes=30,
 objectives=["تربط دالة بحدث.","تقرأ قيمة الإدخال وقت الكتابة.","تمنع إرسال الفورم الافتراضي."],
 intro="الصفحة التفاعلية بترد على أفعال المستخدم: ضغطة، كتابة، إرسال فورم. الأحداث هي الجسر بين المستخدم والكود.",
 concept="addEventListener (تُقرأ: أد إيفنت ليستنر) معناها (أضف مستمع حدث) وبتاخد اسم الحدث ودالة تتنفذ لما يحصل. الأحداث الشائعة: click للضغط، input للكتابة، submit لإرسال الفورم. الدالة بتاخد كائن الحدث e، و preventDefault (تُقرأ: بريفنت ديفولت) معناها (امنع السلوك الافتراضي) — بتستخدمها في submit عشان الصفحة ماتعملش ريفريش. القاعدة الذهبية: خلي الكود يقرأ القيمة من العنصر وقت الحدث، مش وقت التحميل.",
 terms=[("addEventListener","ربط دالة بحدث."),("click / input / submit","أنواع أحداث شائعة."),("event object","كائن فيه تفاصيل الحدث."),("preventDefault","منع السلوك الافتراضي.")],
 steps=["اختار العنصر.","اربط الحدث بالدالة.","اقرأ القيمة جوه الدالة.","امنع السلوك الافتراضي في الفورم."],
 examples=[("الاستماع لحدث ضغط", r"""const btn = document.createElement('button');
let clicks = 0;
btn.addEventListener('click', () => {
  clicks += 1;
});
btn.click();
btn.click();
console.log('عدد الضغطات:', clicks);"""),
 ("حدث الكتابة", r"""const input = document.createElement('input');
input.addEventListener('input', () => {
  console.log('القيمة دلوقتي:', input.value);
});
input.value = 'مرحبا';
input.dispatchEvent(new Event('input'));"""),
 ("إرسال فورم", r"""const form = document.createElement('form');
const name = document.createElement('input');
name.value = 'Ali';
form.appendChild(name);
form.addEventListener('submit', (e) => {
  e.preventDefault();
  console.log('بنبعت:', name.value);
});
form.dispatchEvent(new Event('submit', { cancelable: true }));""")],
 mistakes=[("قراءة القيمة قبل ما المستخدم يكتب","اقرأها جوه دالة الحدث."),("نسيان preventDefault في submit","الصفحة هتعمل ريفريش وتضيع البيانات.")],
 task="اعمل حقل اسم وزرار حفظ. لما تضغط، اطبع تحية بالاسم، ولو الحقل فاضي اطبع رسالة تنبيه.",
 starter="",
 solution=r"""const input = document.createElement('input');
const btn = document.createElement('button');
btn.textContent = 'حفظ';
btn.addEventListener('click', () => {
  const value = input.value.trim();
  if (value === '') {
    console.log('اكتب اسمك الأول');
    return;
  }
  console.log('أهلا ' + value);
});
document.body.appendChild(input);
document.body.appendChild(btn);
input.value = '  Sara  ';
btn.click();""",
 quiz=[("addEventListener بتاخد إيه؟",["اسم الحدث ودالة","رقم","نص بس","ملف"],0,"حدث ودالة."),("preventDefault بتعمل إيه؟",["تمنع السلوك الافتراضي","تحذف العنصر","تطبع","تكبر النص"],0,"تمنع الافتراضي."),("حدث الكتابة اسمه؟",["click","input","submit","load"],1,"input."),("إمتى نقرأ قيمة الحقل؟",["قبل الربط","جوه دالة الحدث","بعد إغلاق الصفحة","مرة واحدة في الأول"],1,"وقت الحدث.")],
 summary=["addEventListener بيربط الحدث بالدالة.","input و click و submit أهم الأحداث.","preventDefault ضروري في الفورمات."],
 homework="اعمل آلة حاسبة بسيطة: حقلين أرقام وقائمة عملية وزرار نتيجة، وتتعامل مع القسمة على صفر برسالة واضحة.")
L['javascript_l20'] = dict(title='تنسيق الأرقام والتواريخ', minutes=30,
 objectives=["تنسق الأرقام والعملات.","تتعامل مع التواريخ.","تحسب الفرق بين تاريخين."],
 intro="الرقم 1234.5 مش كفاية للمستخدم: عايز 1,234.50 جنيه أو ١٬٢٣٤٫٥. والتواريخ محتاجة تنسيق حسب اللغة. الأدوات دي جاهزة في JavaScript.",
 concept="toFixed(n) بتقرّب لعدد منازل عشرية وترجع نص. Intl.NumberFormat (تُقرأ: إنتل نمبر فورمات) بتنسق الأرقام والعملات حسب اللغة، فـ ar-EG بتطلع أرقام عربية. Date (تُقرأ: ديت) بتمثل لحظة زمنية: getFullYear و getMonth (بيبدأ من 0) و getDate. الفرق بين تاريخين بيتحسب بالملي ثانية: (end - start) / (1000*60*60*24) يعطي الأيام.",
 terms=[("toFixed","تثبيت عدد المنازل العشرية."),("Intl.NumberFormat","تنسيق الأرقام حسب اللغة."),("Date","كائن التاريخ والوقت."),("toISOString","صيغة تاريخ قياسية عالمية.")],
 steps=["حدد اللغة والعملة في Intl.","استخدم toFixed للحسابات المالية.","اعمل Date من نص واضح.","احسب الفرق بالملي ثانية وحوّل للأيام."],
 examples=[("تنسيق الأرقام والعملة", r"""const price = 1234.5678;
console.log(price.toFixed(2));
console.log(new Intl.NumberFormat('ar-EG').format(price));
console.log(new Intl.NumberFormat('en-US', { style: 'currency', currency: 'EGP' }).format(price));"""),
 ("التواريخ", r"""const d = new Date('2026-12-05T10:30:00Z');
console.log(d.getFullYear(), d.getMonth() + 1, d.getDate());
console.log(d.toISOString());
console.log(new Intl.DateTimeFormat('ar-EG', { dateStyle: 'full' }).format(d));"""),
 ("الفرق بين تاريخين", r"""const start = new Date('2026-12-01');
const end = new Date('2026-12-05');
const days = (end - start) / (1000 * 60 * 60 * 24);
console.log('عدد الأيام:', days);
console.log('أيام العمل التقريبية:', Math.round((days * 5) / 7));""")],
 mistakes=[("نسيان إن getMonth يبدأ من 0","يناير = 0، فزوّد 1 للعرض."),("حساب الفلوس بـ toFixed والاعتماد عليه في الجمع","toFixed بيرجع نص، احسب بالأرقام ونسّق في الآخر.")],
 task="عندك سعر منتج وضريبة 14%. احسب الإجمالي واطبعه بالجنيه المصري، واطبع تاريخ اليوم بصيغة كاملة بالعربي.",
 starter="const price = 250;\n",
 solution=r"""const price = 250;
const total = price * 1.14;
console.log(new Intl.NumberFormat('ar-EG', { style: 'currency', currency: 'EGP' }).format(total));
console.log(new Intl.DateTimeFormat('ar-EG', { dateStyle: 'full' }).format(new Date('2026-12-05')));""",
 quiz=[("toFixed(2) بترجع إيه؟",["رقم","نص منسق","مصفوفة","تاريخ"],1,"نص."),("getMonth في يناير بترجع؟",["1","0","12","31"],1,"صفر."),("Intl.NumberFormat بتفيد في؟",["التنسيق حسب اللغة","الحساب","الحفظ","الشبكة"],0,"التنسيق."),("الفرق بين تاريخين بيتحسب بوحدة؟",["ثانية","ملي ثانية","دقيقة","يوم"],1,"ملي ثانية.")],
 summary=["toFixed للتنسيق والعرض.","Intl للأرقام والعملات والتواريخ حسب اللغة.","Date بيتعامل بالملي ثانية."],
 homework="اعمل حاسبة عمر: تاخد تاريخ ميلاد وتطبع العمر بالسنين والأيام، وتاريخ اليوم بصيغة عربي كاملة.")
L['javascript_l21'] = dict(title='الأداء والذاكرة', minutes=30,
 objectives=["تقيس سرعة الكود.","تعرف ليه Set و Map أسرع في البحث.","تتجنب إعادة بناء النصوص."],
 intro="الكود البطيء مش بيبان في 10 عناصر، بيبان في 10,000. الدرس ده هيعلمك تقيس قبل ما تحكم.",
 concept="console.time و console.timeEnd بيقيسوا مدة تنفيذ. البحث في مصفوفة بـ find أو includes بيمر على العناصر واحد واحد، فكل ما البيانات تكبر الوقت يكبر. Set و Map بيستخدموا فهرس داخلي، فالبحث فيهم سريع مهما كبر الحجم. بناء النص بـ + جوه حلقة بيعمل نسخ كتير، والأفضل تجمع الأجزاء في مصفوفة وتضمها مرة واحدة بـ join.",
 terms=[("console.time","بدء قياس مدة."),("تعقيد الوقت","علاقة الوقت بحجم البيانات."),("Set / Map","بحث سريع بالفهرس."),("join","ضم الأجزاء مرة واحدة.")],
 steps=["قيس الأول بـ console.time.","حدد الجزء البطيء.","غيّر التركيبة (Set بدل find).","قيس تاني وقارن."],
 examples=[("قياس مدة تنفيذ", r"""console.time('loop');
let sum = 0;
for (let i = 0; i < 100000; i++) sum += i;
console.timeEnd('loop');
console.log('المجموع:', sum);"""),
 ("بحث في مصفوفة مقابل Set", r"""const ids = Array.from({ length: 5000 }, (_, i) => i);
let steps = 0;
for (const id of ids) {
  steps += 1;
  if (id === 4999) break;
}
console.log('خطوات البحث في مصفوفة:', steps);
const set = new Set(ids);
console.log('هل موجود؟', set.has(4999));"""),
 ("بناء نص كبير", r"""const parts = [];
for (let i = 0; i < 5; i++) parts.push('سطر ' + (i + 1));
console.log(parts.join('\n'));""")],
 mistakes=[("تحسين الكود من غير قياس","هتضيع وقت في حاجة مش هي المشكلة."),("استخدام includes جوه حلقة كبيرة","بقى بطيء جدًا. استخدم Set.")],
 task="قيس الفرق: مرة ابحث عن 1000 رقم داخل مصفوفة بـ includes، ومرة في Set، واطبع ملاحظتك من القياس.",
 starter="",
 solution=r"""const data = Array.from({ length: 20000 }, (_, i) => i);
const set = new Set(data);
console.time('array');
let found = 0;
for (let i = 0; i < 1000; i++) if (data.includes(i)) found += 1;
console.timeEnd('array');
console.time('set');
let found2 = 0;
for (let i = 0; i < 1000; i++) if (set.has(i)) found2 += 1;
console.timeEnd('set');
console.log(found === found2);""",
 quiz=[("console.timeEnd بتطبع إيه؟",["المدة","المجموع","الخطأ","النص"],0,"المدة."),("ليه Set أسرع في البحث؟",["بتستخدم فهرس داخلي","أصغر","بتستخدم الشبكة","مش أسرع"],0,"فهرس داخلي."),("بناء نص بـ + جوه حلقة كبيرة؟",["الأسرع","بيعمل نسخ كتير","مستحيل","مش بيفرق"],1,"نسخ كتير."),("أول خطوة في تحسين الأداء؟",["غيّر الكود فورًا","قيس","احذف الميزة","استخدم مكتبة"],1,"القياس.")],
 summary=["قيس قبل ما تحسّن.","Set و Map للبحث السريع.","اجمع النصوص ثم join."],
 homework="اكتب مقارنة بين filter().length و some() للبحث عن عنصر واحد في مصفوفة 100,000 عنصر، وقيس بالميلي ثانية واكتب النتيجة في تعليق.")
L['javascript_l22'] = dict(title='الاختبارات والتصحيح', minutes=30,
 objectives=["تكتب اختبار بسيط.","تقرأ رسائل الأخطاء.","تستخدم الوضع الصارم."],
 intro="الكود من غير اختبار مجرد أمل. اختبار صغير بسيط بيحميك من رجوع الأخطاء القديمة كل مرة تعدل.",
 concept="فكرة الاختبار: تنادي الدالة بقيمة معروفة وتقارن الناتج بالمتوقع. لو مختلف يبقى فيه مشكلة. assertEqual أبسط شكل للاختبار. JSON.stringify بيساعدك تشوف الحالة كاملة وقت التصحيح. الوضع الصارم 'use strict' بيحوّل الأخطاء الصامتة لأخطاء ظاهرة، زي الكتابة على كائن متجمد، فبتلاقي المشكلة بدري.",
 terms=[("assert","تأكيد إن قيمة مطابقة للمتوقع."),("test case","حالة اختبار واحدة."),("debugging","تتبع سبب الخطأ."),("use strict","وضع صارم يمنع أخطاء صامتة."),("Object.freeze","تجميد كائن ضد التعديل.")],
 steps=["اكتب الدالة.","اكتب الحالات: عادي، حد، غلط.","قارن الناتج بالمتوقع.","صلّح وكرر."],
 examples=[("اختبار بسيط", r"""function add(a, b) {
  return a + b;
}
function assertEqual(actual, expected, name) {
  const ok = actual === expected;
  console.log((ok ? 'نجح' : 'فشل') + ': ' + name);
  if (!ok) console.log('متوقع', expected, 'طلع', actual);
}
assertEqual(add(2, 3), 5, 'جمع رقمين');
assertEqual(add(-1, 1), 0, 'سالب وموجب');
assertEqual(add('2', 3), 5, 'نص ورقم');"""),
 ("تصحيح بطباعة الحالة", r"""const cart = [{ name: 'خبز', qty: 2, price: 10 }, { name: 'لبن', qty: 1, price: 15 }];
const total = cart.reduce((s, item) => s + item.qty * item.price, 0);
console.log('عدد الأصناف:', cart.length);
console.log('الإجمالي:', total);
console.log(JSON.stringify(cart, null, 2));"""),
 ("الخطأ الصامت والوضع الصارم", r"""function loose() {
  const frozen = Object.freeze({ name: 'A' });
  frozen.name = 'B';
  return frozen.name;
}
function strictSet() {
  'use strict';
  const frozen = Object.freeze({ name: 'A' });
  frozen.name = 'B';
  return frozen.name;
}
console.log('بدون صرامة:', loose());
try {
  strictSet();
} catch (e) {
  console.log('مع الصرامة:', e.name);
}""")],
 mistakes=[("اختبار الحالة السهلة بس","اختبر الحدود: صفر، فاضي، سالب، نص."),("مسح الاختبار بعد ما ينجح","سيبه، هو اللي هيحميك بعدين.")],
 task="اكتب دالة بتحسب خصم 10% لو المبلغ فوق 100، واختبرها بثلاث حالات: 50 و100 و200.",
 starter="",
 solution=r"""function discount(total) {
  return total > 100 ? total * 0.9 : total;
}
function assertEqual(actual, expected, name) {
  console.log((actual === expected ? 'نجح' : 'فشل') + ': ' + name);
}
assertEqual(discount(50), 50, 'أقل من الحد');
assertEqual(discount(100), 100, 'عند الحد بالظبط');
assertEqual(discount(200), 180, 'فوق الحد');""",
 quiz=[("الاختبار بيقارن إيه؟",["الناتج بالمتوقع","الكود بالملف","الاسم بالمسار","اللون"],0,"الناتج بالمتوقع."),("use strict بيفيد بإيه؟",["يسرّع الكود","يظهر الأخطاء الصامتة","يحذف الكود","يطبع"],1,"يظهر الأخطاء."),("Object.freeze بتعمل إيه؟",["تمنع تعديل الكائن","تحذف الكائن","تنسخه","تطبعه"],0,"تمنع التعديل."),("إيه أهم حالة اختبار؟",["السهلة","الحدود والقيم الغريبة","الأخيرة","مفيش"],1,"الحدود.")],
 summary=["الاختبار يقارن الناتج بالمتوقع.","اختبر الحدود مش الأمثلة السهلة.","use strict بيكشف الأخطاء الصامتة."],
 homework="خد دالة من مشروعك القديم واكتب لها 5 حالات اختبار: عادي، صفر، سالب، فاضي، ونوع غلط، وصلّح أي حالة تفشل.")
L['javascript_l23'] = dict(title='مشروع: محلل CSV وتقرير مبيعات', minutes=45,
 objectives=["تقرأ نص CSV وتحوله بيانات.","تحسب إجماليات وتطبع تقرير.","تتعامل مع صفوف ناقصة."],
 intro="المشروع ده بيجمع كل اللي اتعلمته: نصوص، مصفوفات، كائنات، reduce، وطباعة تقرير. ده شغل حقيقي بيتعمل كل يوم في الشركات.",
 concept="خطوات تحليل CSV: اقسم النص لأسطر بـ split('\\n')، أول سطر هو العناوين، الباقي صفوف. لكل صف اقسم بـ ',' واربط كل خانة بعنوانها في كائن. حوّل الأرقام بـ Number لأن كل خانة جاية كنص. بعد كده استخدم reduce للإجمالي و forEach للطباعة. لو صف ناقص، تحقق من الطول قبل ما تستخدمه.",
 terms=[("CSV","ملف قيم مفصولة بفواصل."),("header","سطر العناوين."),("parse","تحليل النص لبيانات."),("تقرير","ملخص محسوب من البيانات.")],
 steps=["اقسم النص لأسطر.","خد العناوين من أول سطر.","حوّل كل صف لكائن بأرقام.","احسب الإجمالي واطبع التقرير."],
 examples=[("تحليل CSV", r"""const csv = 'اسم,كمية,سعر\nخبز,2,10\nلبن,3,15\nجبن,1,40';
const lines = csv.trim().split('\n');
const head = lines[0].split(',');
const rows = lines.slice(1).map((line) => {
  const cells = line.split(',');
  return { name: cells[0], qty: Number(cells[1]), price: Number(cells[2]) };
});
console.log(head);
console.log(rows);"""),
 ("حساب الإجمالي وأغلى صنف", r"""const rows = [
  { name: 'خبز', qty: 2, price: 10 },
  { name: 'لبن', qty: 3, price: 15 },
  { name: 'جبن', qty: 1, price: 40 },
];
const total = rows.reduce((s, r) => s + r.qty * r.price, 0);
console.log('الإجمالي:', total);
const top = [...rows].sort((a, b) => b.qty * b.price - a.qty * a.price)[0];
console.log('أغلى صنف:', top.name);"""),
 ("تقرير مع تحقق", r"""const raw = 'اسم,كمية\nخبز,2\nصف ناقص\nلبن,3';
const lines = raw.trim().split('\n').slice(1);
let total = 0;
for (const line of lines) {
  const cells = line.split(',');
  if (cells.length < 2) {
    console.log('صف ناقص واتجاهل:', line);
    continue;
  }
  const qty = Number(cells[1]);
  if (Number.isNaN(qty)) {
    console.log('كمية غير رقمية:', line);
    continue;
  }
  total += qty;
}
console.log('إجمالي الكميات:', total);""")],
 mistakes=[("نسيان تحويل النص لرقم","'2' + '3' بتطلع '23' مش 5."),("الاعتقاد إن كل الصفوف كاملة","تحقق من عدد الخانات قبل القراءة.")],
 task="عندك نص CSV للمصروفات (بند,مبلغ). اطبع كل بند ومبلغه، والإجمالي، وأكبر بند.",
 starter="const csv = 'بند,مبلغ\\nمواصلات,50\\nأكل,120\\nنت,80';\n",
 solution=r"""const csv = 'بند,مبلغ\nمواصلات,50\nأكل,120\nنت,80';
const rows = csv.trim().split('\n').slice(1).map((line) => {
  const [name, amount] = line.split(',');
  return { name, amount: Number(amount) };
});
rows.forEach((r) => console.log(r.name, r.amount));
const total = rows.reduce((s, r) => s + r.amount, 0);
console.log('الإجمالي:', total);
console.log('أكبر بند:', [...rows].sort((a, b) => b.amount - a.amount)[0].name);""",
 quiz=[("أول سطر في CSV عادة إيه؟",["بيانات","العناوين","تعليق","فاضي"],1,"العناوين."),("كل خانة من CSV نوعها؟",["رقم","نص","منطقي","تاريخ"],1,"نص."),("إجمالي صفوف بيتحسب بإيه؟",["reduce","map","filter","find"],0,"reduce."),("الصف الناقص نتعامل معاه إزاي؟",["نتجاهله بتحقق","نكسر البرنامج","نخمن","نحذف الملف"],0,"تحقق وتجاهل.")],
 summary=["CSV بيتحلل لأسطر ثم كائنات.","كل خانة نص ولازم تحويل.","تحقق من الصفوف قبل الحساب."],
 homework="طوّر المشروع: اقرأ CSV فيه بند وتاريخ ومبلغ، واطبع إجمالي كل شهر، وأكبر بند في كل شهر، مع تجاهل الصفوف الناقصة برسالة.")
L['javascript_l24'] = dict(title='المشروع النهائي: محرك استعلام صغير', minutes=60,
 objectives=["تبني دوال where و orderBy و groupSum.","تركب استعلام من خطوات صغيرة.","تطبع نتيجة منظمة."],
 intro="ده مشروع التخرج في الكورس. هتبني محرك استعلام صغير في الذاكرة — نفس فكرة قواعد البيانات، لكن بكود أنت كتبته، فتفهم اللي بيحصل جواها بدل ما تستخدمه كصندوق أسود.",
 concept="محرك الاستعلام بيتكون من خطوات: where بتفلتر الصفوف بشرط، orderBy بترتب نسخة حسب مفتاح، groupSum بتجمع قيمة حسب مفتاح تاني. كل دالة بتاخد مصفوفة وترجع مصفوفة جديدة، فتقدر تركّبهم ورا بعض. الفكرة الهندسية المهمة: كل دالة صغيرة ومستقلة وسهلة الاختبار، والتركيب بينهم هو اللي بيعمل القوة.",
 terms=[("where","تصفية الصفوف بشرط."),("orderBy","ترتيب حسب مفتاح."),("groupSum","تجميع وجمع حسب مفتاح."),("pipeline","تركيب خطوات ورا بعض."),("query","طلب بيانات.")],
 steps=["اكتب where واختبرها.","اكتب orderBy بترتيب تصاعدي وتنازلي.","اكتب groupSum بـ Map.","ركّب الاستعلام كامل واطبع النتيجة."],
 examples=[("where و orderBy", r"""const rows = [
  { id: 1, city: 'Cairo', sales: 120 },
  { id: 2, city: 'Giza', sales: 80 },
  { id: 3, city: 'Cairo', sales: 200 },
];
function where(list, test) {
  return list.filter(test);
}
function orderBy(list, key, dir = 'asc') {
  return [...list].sort((a, b) => (dir === 'asc' ? a[key] - b[key] : b[key] - a[key]));
}
const big = where(rows, (r) => r.sales >= 100);
console.log('عدد الصفوف الكبيرة:', big.length);
console.log(orderBy(big, 'sales', 'desc').map((r) => r.id));"""),
 ("groupSum بالتجميع", r"""const rows = [
  { city: 'Cairo', sales: 120 },
  { city: 'Giza', sales: 80 },
  { city: 'Cairo', sales: 200 },
];
function groupSum(list, key, valueKey) {
  const out = new Map();
  for (const row of list) out.set(row[key], (out.get(row[key]) || 0) + row[valueKey]);
  return [...out.entries()].map(([k, total]) => ({ key: k, total }));
}
console.log(groupSum(rows, 'city', 'sales'));"""),
 ("الاستعلام الكامل", r"""const rows = [
  { id: 1, city: 'Cairo', sales: 120 },
  { id: 2, city: 'Giza', sales: 80 },
  { id: 3, city: 'Cairo', sales: 200 },
  { id: 4, city: 'Alex', sales: 150 },
];
const where = (list, test) => list.filter(test);
const orderBy = (list, key) => [...list].sort((a, b) => b[key] - a[key]);
const groupSum = (list, key, valueKey) => {
  const out = new Map();
  for (const row of list) out.set(row[key], (out.get(row[key]) || 0) + row[valueKey]);
  return [...out.entries()].map(([k, total]) => ({ k, total }));
};
const result = orderBy(where(rows, (r) => r.sales >= 100), 'sales');
console.log(result.map((r) => r.id));
console.log(groupSum(result, 'city', 'sales'));""")],
 mistakes=[("استخدام sort على المصفوفة الأصلية","خد نسخة [...list] عشان ماتغيّرش بيانات المصدر."),("نسيان القيمة الابتدائية في التجميع","(out.get(k) || 0) بيمنع NaN.")],
 task="زوّد على المحرك دالة countBy بترجع عدد الصفوف لكل مدينة، وركّب استعلام: الصفوف اللي مبيعاتها فوق 100، مرتبة تنازلي، ثم عدّها.",
 starter="",
 solution=r"""const rows = [
  { id: 1, city: 'Cairo', sales: 120 },
  { id: 2, city: 'Giza', sales: 80 },
  { id: 3, city: 'Cairo', sales: 200 },
];
const where = (list, test) => list.filter(test);
const orderBy = (list, key) => [...list].sort((a, b) => b[key] - a[key]);
const countBy = (list, key) => {
  const out = new Map();
  for (const row of list) out.set(row[key], (out.get(row[key]) || 0) + 1);
  return [...out.entries()].map(([k, n]) => ({ k, n }));
};
const result = orderBy(where(rows, (r) => r.sales > 100), 'sales');
console.log(result.map((r) => r.id));
console.log(countBy(result, 'city'));""",
 quiz=[("where بتعمل إيه؟",["ترتب","تفلتر","تجمع","تحذف"],1,"تفلتر."),("orderBy لازم تنسخ المصفوفة ليه؟",["عشان ماتغيّرش الأصل","عشان السرعة","عشان الحجم","مش لازم"],0,"حماية الأصل."),("groupSum بتستخدم إيه للتجميع؟",["مصفوفة","Map","Set","نص"],1,"Map."),("أهم فكرة في المحرك؟",["دوال كبيرة","دوال صغيرة مستقلة وتركيب","مكتبات جاهزة","ملفات كتير"],1,"دوال صغيرة تتركب.")],
 summary=["كل خطوة دالة صغيرة ترجع مصفوفة جديدة.","التركيب بيعمل الاستعلام الكامل.","المحرك الصغير بيوضح فكرة قواعد البيانات."],
 homework="طوّر المحرك لمشروع حقيقي: أضف دالة select لاختيار أعمدة، ودالة limit، واقرأ البيانات من نص CSV، واطبع تقرير شهري منسق.")
