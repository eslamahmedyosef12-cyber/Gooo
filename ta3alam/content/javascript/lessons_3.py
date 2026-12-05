# -*- coding: utf-8 -*-
L = {}
L['javascript_l9'] = dict(title='المصفوفات المتقدمة: sort و find و flatMap', minutes=30,
 objectives=["ترتب مصفوفة بدون ما تبوّظ الأصل.","تستخدم find و some و every.","تفرد المصفوفات المتشعبة وتجمع الأرقام."],
 intro="المصفوفة هي أكثر حاجة هتشتغل عليها. في الدرس ده هنتعلم الأدوات اللي بتوفر عليك حلقات كتير وتخلي الكود أقصر وأوضح.",
 concept="sort بترتب المصفوفة نفسها وبترجع نفس المصفوفة، فلو عايز تحافظ على الأصل اعمل نسخة بـ [...] الأول. sort بتقارن كنصوص لو ماديتهاش دالة مقارنة، عشان كده الأرقام لازم (a, b) => a - b. find بترجع أول عنصر بيحقق الشرط أو undefined. some بترجع true لو عنصر واحد على الأقل بيحقق، every بترجع true لو كلهم بيحققوا. flat بتفرد مستوى واحد من التشعب، flatMap بتعمل map وبعدين تفرد الناتج، و reduce بتجمع المصفوفة في قيمة واحدة.",
 terms=[("sort","ترتيب عناصر المصفوفة حسب دالة مقارنة."),("find","أول عنصر بيحقق شرط، أو undefined."),("some / every","هل فيه عنصر؟ / هل كلهم؟"),("flatMap","تحويل لكل عنصر ثم فرد الناتج في مصفوفة واحدة."),("reduce","تجميع المصفوفة في قيمة واحدة.")],
 steps=["اعمل نسخة لو مش عايز تغيّر الأصل.","مّر دالة مقارنة للأرقام في sort.","استخدم find للعنصر و some/every للسؤال المنطقي.","استخدم reduce للتجميع."],
 examples=[("ترتيب وأخذ جزء", r"""const nums = [5, 1, 9, 3];
console.log([...nums].sort((a, b) => a - b));
console.log(nums);
console.log(nums.slice(0, 2));"""),
 ("find و some و every", r"""const ages = [12, 17, 21, 15];
console.log(ages.find((a) => a >= 18));
console.log(ages.some((a) => a >= 18));
console.log(ages.every((a) => a >= 18));"""),
 ("flat و flatMap و reduce", r"""const orders = [[10, 20], [30]];
console.log(orders.flat());
const words = ['أهلا', 'بالعالم'];
console.log(words.flatMap((w) => w.split('')));
console.log([1, 2, 3, 4].reduce((sum, n) => sum + n, 0));""")],
 mistakes=[("ترتيب أرقام من غير دالة مقارنة","[10, 9, 100].sort() بيطلع 10, 100, 9 لأنها بتقارن نصوص. استخدم (a, b) => a - b."),("الاعتقاد إن sort بترجع نسخة","sort بتغيّر المصفوفة الأصلية، خد نسخة بـ [...] الأول.")],
 task="عندك مصفوفة أسعار. اطبع السعر الأعلى، ومجموع الأسعار اللي فوق 100 بس، وهل كل الأسعار موجبة.",
 starter="const prices = [120, 80, 300, 45, 210];\n",
 solution=r"""const prices = [120, 80, 300, 45, 210];
const sorted = [...prices].sort((a, b) => b - a);
console.log('الأعلى:', sorted[0]);
const big = prices.filter((p) => p > 100).reduce((s, p) => s + p, 0);
console.log('مجموع اللي فوق 100:', big);
console.log('كلها موجبة؟', prices.every((p) => p > 0));""",
 quiz=[("إزاي ترتب أرقام ترتيب صح؟",["nums.sort()","nums.sort((a, b) => a - b)","nums.order()","nums.reverse()"],1,"لازم دالة مقارنة للأرقام."),("find بترجع إيه لو مفيش نتيجة؟",["null","0","undefined","false"],2,"undefined."),("every بترجع true امتى؟",["لو عنصر واحد بيحقق","لو كل العناصر بتحقق","لو المصفوفة فاضية بس","لو فيه خطأ"],1,"كل العناصر."),("flatMap بتعمل إيه؟",["ترتب","تحول كل عنصر وتفرد الناتج","تحذف المكرر","تجمع الأرقام"],1,"map ثم flat.")],
 summary=["sort بتغيّر الأصل، فخد نسخة.","find / some / every بتسأل أسئلة على العناصر.","reduce بتجمع المصفوفة في قيمة واحدة."],
 homework="عندك مصفوفة درجات طلبة. اطبع أعلى درجة، ومتوسط الدرجات اللي نجحت (>= 50)، وعدد الراسبين.")
L['javascript_l10'] = dict(title='النصوص المتقدمة والتعبيرات النمطية', minutes=30,
 objectives=["تقسّم النص وتضمه.","تستخدم includes و replaceAll.","تتحقق من صيغة نص بتعبير نمطي."],
 intro="أغلب شغل البرمجة الحقيقي نصوص: إيميلات، أسماء، ملفات. الأدوات دي هتخليك تتعامل مع النص بثقة.",
 concept="split بترجع مصفوفة أجزاء، و join بترجعهم نص واحد بفاصل تختاره. includes بترجع true/false، و indexOf بترجع المكان أو -1. replace بتغيّر أول تطابق بس، replaceAll بتغيّر كل التطابقات. trim بتشيل المسافات من الطرفين، padStart بتحط حروف قبل النص لحد طول معين. التعبير النمطي (Regular Expression) هو نمط بين / / و test بتقولك هل النص مطابق.",
 terms=[("split / join","تقسيم نص لمصفوفة / ضم مصفوفة لنص."),("replaceAll","استبدال كل التطابقات."),("trim","حذف المسافات من أول وآخر النص."),("Regular Expression","نمط للبحث والمطابقة داخل النص."),("test","دالة التعبير النمطي اللي بترجع true/false.")],
 steps=["حدد الفاصل واقسم بـ split.","استخدم includes للبحث السريع.","نضّف النص بـ trim قبل المقارنة.","اختبر الصيغة بتعبير نمطي."],
 examples=[("تقسيم وضم", r"""const csv = 'Ali,20,Cairo';
const parts = csv.split(',');
console.log(parts);
console.log(parts.join(' | '));"""),
 ("بحث واستبدال", r"""const text = 'JavaScript لغة JavaScript';
console.log(text.includes('لغة'));
console.log(text.indexOf('لغة'));
console.log(text.replace('JavaScript', 'JS'));
console.log(text.replaceAll('JavaScript', 'JS'));"""),
 ("تنظيف وتحقق", r"""const email = 'yosef@example.com';
const ok = /^[\w.]+@[\w.]+\.\w+$/.test(email);
console.log(ok);
console.log('  hi  '.trim());
console.log('5'.padStart(3, '0'));""")],
 mistakes=[("نسيان إن replace بتغيّر أول تطابق بس","استخدم replaceAll لو عايز كل التطابقات."),("مقارنة نص فيه مسافات من غير trim","' Ali' === 'Ali' بترجع false، نضّف الأول.")],
 task="عندك نص فيه أسماء مفصولة بفاصلة ومسافات. نظّفهم، اطبع عددهم، واطبع كل اسم في سطر بحروف كبيرة.",
 starter="const raw = ' ali , sara , omar ';\n",
 solution=r"""const raw = ' ali , sara , omar ';
const names = raw.split(',').map((n) => n.trim().toUpperCase());
console.log('العدد:', names.length);
for (const n of names) console.log(n);""",
 quiz=[("split بترجع إيه؟",["نص","مصفوفة","رقم","كائن"],1,"مصفوفة أجزاء."),("replaceAll بتغيّر إيه؟",["أول تطابق","كل التطابقات","آخر تطابق","ولا حاجة"],1,"كل التطابقات."),("trim بتعمل إيه؟",["تحذف النص كله","تشيل المسافات من الطرفين","تكبّر الحروف","تضيف مسافات"],1,"تنضيف الأطراف."),("test بترجع إيه؟",["النص المطابق","true أو false","رقم المكان","مصفوفة"],1,"قيمة منطقية.")],
 summary=["split و join للنص والمصفوفة.","replaceAll لكل التطابقات و trim للتنظيف.","التعبير النمطي بيتحقق من الصيغة."],
 homework="اكتب دالة بتستقبل رقم موبايل مصري وتتحقق إنه 11 رقم ويبدأ بـ 01، وترجع رسالة واضحة لو غلط.")
L['javascript_l11'] = dict(title='JSON والنسخ العميق', minutes=30,
 objectives=["تحول الكائن لنص والعكس.","تفرّق بين النسخة السطحية والعميقة.","تتعامل مع JSON غير صالح."],
 intro="JSON هي الصيغة اللي البيانات بتتبعت بيها بين التطبيقات والسيرفرات. فهمها شرط لأي شغل حقيقي.",
 concept="JSON.stringify بتحول الكائن لنص، و JSON.parse بترجع النص كائن. النص لازم يكون صالح: المفاتيح بين علامتي تنصيص، ومفيش فاصلة زيادة في الآخر. النسخة السطحية {...obj} بتنسخ المستوى الأول بس، فأي مصفوفة أو كائن جوه بيتشارك في نفس المكان. النسخة العميقة بـ JSON.parse(JSON.stringify(obj)) بتنسخ كل المستويات، وفي بيئات حديثة structuredClone(obj) بتعمل نفس الحاجة.",
 terms=[("JSON","صيغة نصية لتبادل البيانات."),("stringify","تحويل كائن إلى نص JSON."),("parse","تحويل نص JSON إلى كائن."),("نسخة سطحية","نسخ المستوى الأول فقط."),("نسخة عميقة","نسخ كل المستويات.")],
 steps=["حوّل بـ JSON.stringify وشوف النص.","رجّعه كائن بـ JSON.parse.","لو محتاج تعديل مستقل، خد نسخة عميقة.","لُف الـ parse في try/catch لو النص جاي من بره."],
 examples=[("كائن ونص", r"""const user = { name: 'Sara', age: 20, skills: ['HTML', 'JS'] };
const text = JSON.stringify(user);
console.log(text);
const back = JSON.parse(text);
console.log(back.skills[1]);"""),
 ("سطحية مقابل عميقة", r"""const original = { list: [1, 2] };
const shallow = { ...original };
shallow.list.push(3);
console.log(original.list);
const deep = JSON.parse(JSON.stringify(original));
deep.list.push(4);
console.log(original.list, deep.list);"""),
 ("JSON غير صالح", r'''const bad = '{"name": "Ali",}';
try {
  JSON.parse(bad);
} catch (e) {
  console.log('JSON غير صالح:', e.name);
}''')],
 mistakes=[("فاصلة زيادة قبل قوس الإغلاق في JSON","JSON مش بيقبل فاصلة أخيرة، امسحها."),("الاعتقاد إن {...obj} نسخة كاملة","دي سطحية، الكائنات والمصفوفات الداخلية بتفضل مشتركة.")],
 task="عندك كائن فيه بيانات طالب ومصفوفة درجاته. خد نسخة عميقة، ضيف درجة جديدة للنسخة، واطبع درجات الأصل والنسخة.",
 starter="const student = { name: 'Ali', grades: [10, 20] };\n",
 solution=r"""const student = { name: 'Ali', grades: [10, 20] };
const copy = JSON.parse(JSON.stringify(student));
copy.grades.push(30);
console.log('الأصل:', student.grades);
console.log('النسخة:', copy.grades);""",
 quiz=[("JSON.parse بتعمل إيه؟",["تحول كائن لنص","تحول نص لكائن","تحذف الكائن","تنسخ الملف"],1,"نص إلى كائن."),("النسخة السطحية بتنسخ إيه؟",["كل المستويات","المستوى الأول بس","ولا حاجة","المصفوفات بس"],1,"المستوى الأول."),("إيه اللي مش مسموح في JSON؟",["النصوص","فاصلة زيادة قبل الإغلاق","الأرقام","القيم المنطقية"],1,"الفاصلة الزيادة."),("structuredClone بتعمل إيه؟",["نسخة عميقة","نسخة سطحية","تحويل لنص","حذف"],0,"نسخة عميقة حديثة.")],
 summary=["JSON.stringify و JSON.parse للتحويل بين الكائن والنص.","{...obj} سطحية فقط.","غلف parse بـ try/catch لو النص خارجي."],
 homework="اعمل سجل مهام: مصفوفة كائنات، احفظها كنص JSON، اقرأها تاني، وأضف مهمة جديدة للنسخة من غير ما تغيّر الأصل.")
L['javascript_l12'] = dict(title='Map و Set والقيم الفريدة', minutes=25,
 objectives=["تعدّ التكرار بـ Map.","تشيل المكرر بـ Set.","تعرف امتى تستخدم Map بدل كائن عادي."],
 intro="لو محتاج تجمع قيم فريدة أو تعدّ حاجات، Map و Set أنضف وأسرع من الحلول اليدوية.",
 concept="Map بتخزن مفتاح وقيمة وبتفتكر ترتيب الإضافة، ومفاتيحها ممكن تكون أي حاجة (حتى كائن أو رقم). get بترجع القيمة أو undefined، has بتقولك المفتاح موجود، set بتضيف، size بعدد العناصر. Set مجموعة قيم فريدة: لو ضفت قيمة موجودة بتتجاهل. [...set] بتحولها لمصفوفة. الفرق المهم: الكائن العادي بيحوّل كل المفاتيح لنصوص، فالرقم 1 والنص '1' بيتعارضوا، لكن Map بتفرق بينهم.",
 terms=[("Map","قاموس مفاتيح وقيم بأي نوع مفاتيح."),("Set","مجموعة قيم بدون تكرار."),("has","هل المفتاح/القيمة موجودة؟"),("size","عدد العناصر."),("entries","أزواج المفتاح والقيمة.")],
 steps=["اعمل new Map أو new Set.","استخدم set/get/has للتعديل والقراءة.","حوّل لـ مصفوفة بـ [...] لما تحتاج.","استخدم Map لو المفاتيح مش نصوص."],
 examples=[("عدّ التكرار", r"""const words = ['تفاح', 'موز', 'تفاح'];
const count = new Map();
for (const w of words) count.set(w, (count.get(w) || 0) + 1);
console.log([...count.entries()]);
console.log(count.get('تفاح'));"""),
 ("قيم فريدة", r"""const tags = ['js', 'css', 'js', 'html'];
const unique = new Set(tags);
console.log(unique.size);
console.log([...unique]);
console.log(unique.has('css'));"""),
 ("Map مقابل كائن", r"""const m = new Map();
m.set(1, 'واحد');
m.set('1', 'نص واحد');
console.log(m.size, m.get(1), m.get('1'));
const o = {};
o[1] = 'واحد';
o['1'] = 'نص واحد';
console.log(Object.keys(o).length);""")],
 mistakes=[("نسيان إن الكائن بيحوّل المفاتيح لنص","لو المفاتيح أرقام أو كائنات استخدم Map."),("استخدام Set وانت محتاج قيمة لكل مفتاح","Set للتفريد، Map للقاموس.")],
 task="عندك مصفوفة أصوات. اطبع كل قيمة فريدة، وعدد المرات اللي اتكررت فيها كل قيمة.",
 starter="const votes = ['أحمد', 'سارة', 'أحمد', 'منى', 'أحمد'];\n",
 solution=r"""const votes = ['أحمد', 'سارة', 'أحمد', 'منى', 'أحمد'];
const tally = new Map();
for (const v of votes) tally.set(v, (tally.get(v) || 0) + 1);
console.log('الفريد:', [...new Set(votes)]);
for (const [name, n] of tally) console.log(name, n);""",
 quiz=[("Map بتفرق بين 1 و '1'؟",["لأ","أيوة","بترمي خطأ","بتضيفهم مع بعض"],1,"المفاتيح بأنواعها."),("Set بتحتفظ بالمكرر؟",["أيوة","لأ","مرة واحدة بس لو رقم","حسب النوع"],1,"قيم فريدة."),("count.get(w) || 0 بيعمل إيه؟",["بيرمي خطأ","بيرجع 0 لو مفيش قيمة","بيحذف المفتاح","بيضيف 1"],1,"قيمة افتراضية."),("إزاي تحول Set لمصفوفة؟",["set.toArray()","[...set]","set.join()","Array(set)"],1,"بالـ spread.")],
 summary=["Map قاموس بأي نوع مفاتيح وبيحفظ الترتيب.","Set للقيم الفريدة.","الكائن العادي بيحوّل المفاتيح لنصوص."],
 homework="عندك سجل زيارات لموقع. اطبع عدد الزوار الفريدين، وأكتر زائر زار الموقع، وترتيب الزوار حسب عدد الزيارات.")
L['javascript_l13'] = dict(title='الدوال العليا و memoize و compose', minutes=30,
 objectives=["تمرر دالة كوسيط.","تبني memoize بالـ closure.","تركّب دالتين في دالة واحدة."],
 intro="في JavaScript الدالة قيمة زي أي قيمة: تخزنها، تبعتها، ترجعها. الفكرة دي هي أساس كل المكتبات الكبيرة.",
 concept="الدالة العليا هي دالة بتاخد دالة أو ترجع دالة. الـ closure هي إن الدالة الداخلية بتفضل شايفة متغيرات الدالة الخارجية حتى بعد ما تخلص. memoize بتستغل الـ closure إنها تحفظ نتائج سابقة في Map وترجعها بسرعة. compose بتاخد دالتين وترجع دالة بتنفذ اليمين الأول ثم الشمال، وده بيخليك تبني عمليات مركبة من قطع صغيرة.",
 terms=[("دالة عليا","دالة بتاخد دالة أو ترجع دالة."),("closure","دالة بتفتكر متغيرات محيطها."),("memoize","تخزين نتائج الدالة لإعادة استخدامها."),("compose","تركيب دالتين بترتيب من اليمين للشمال.")],
 steps=["اكتب الدالة الصغيرة.","مررها كوسيط أو رجعها.","خزّن النتائج في closure لما الحساب غالي.","اختبر النتيجة قبل وبعد التركيب."],
 examples=[("دالة بتاخد دالة", r"""function applyTwice(fn, value) {
  return fn(fn(value));
}
const double = (n) => n * 2;
console.log(applyTwice(double, 3));"""),
 ("memoize بالـ closure", r"""function memoize(fn) {
  const cache = new Map();
  return (n) => {
    if (cache.has(n)) return cache.get(n) + ' (من الذاكرة)';
    const result = fn(n);
    cache.set(n, result);
    return result;
  };
}
const slow = (n) => n * n;
const fast = memoize(slow);
console.log(fast(4));
console.log(fast(4));"""),
 ("تركيب الدوال", r"""const trim = (s) => s.trim();
const upper = (s) => s.toUpperCase();
const compose = (f, g) => (x) => f(g(x));
const clean = compose(upper, trim);
console.log(clean('  ali  '));""")],
 mistakes=[("نسيان إن الكاش لازم يكون جوه الدالة","لو حطيته بره هيتشارك بين كل الاستخدامات ويديك نتائج غلط."),("عكس ترتيب compose","compose(f, g)(x) بتنفذ g الأول.")],
 task="اكتب دالة عليا repeat(fn, times) بتنفذ الدالة عدد مرات وترجع مصفوفة النتائج، وجربها على دالة بتزوّد رقم.",
 starter="",
 solution=r"""function repeat(fn, times) {
  const out = [];
  for (let i = 0; i < times; i++) out.push(fn(i));
  return out;
}
console.log(repeat((i) => i * 10, 4));""",
 quiz=[("الـ closure بتخلي الدالة تفتكر إيه؟",["ولا حاجة","متغيرات محيطها","الملفات","الشبكة"],1,"متغيرات المحيط."),("memoize بتحفظ النتائج فين؟",["في ملف","في Map جوه الـ closure","في console","في JSON"],1,"Map في الـ closure."),("compose(f, g)(x) بتنفذ إيه الأول؟",["f","g","الاتنين مع بعض","ولا واحد"],1,"g الأول."),("الدالة العليا هي؟",["دالة بترجع رقم","دالة بتاخد أو ترجع دالة","دالة بدون وسائط","دالة في كلاس"],1,"بتاخد أو ترجع دالة.")],
 summary=["الدوال قيم في JavaScript.","الـ closure بتحفظ الحالة بين الاستخدامات.","compose بتبني عمليات مركبة من دوال صغيرة."],
 homework="اكتب memoize بنفسك وطبّقها على دالة بتحسب مجموع الأرقام من 1 لـ n، واطبع النتيجة مرتين وقيس الفرق في الوقت بـ console.time.")
L['javascript_l14'] = dict(title='this و bind والبروتوتايب', minutes=30,
 objectives=["تعرف this بتشاور على إيه.","تصلح فقدان this بـ bind.","تفهم البروتوتايب كمصدر للخصائص."],
 intro="this من أكتر الحاجات اللي بتلخبط المبتدئين، لكن قاعدتها بسيطة: قيمتها بتتحدد وقت التنفيذ حسب مين نادى الدالة.",
 concept="لو الدالة اتندت كـ obj.method() فـ this هي obj. لو الدالة اتندت لوحدها fn() فـ this بتبقى الكائن العام (أو undefined في الوضع الصارم strict). الدالة السهمية (arrow) مالهاش this خاص، بتاخد this من المكان اللي اتكتبت فيه. bind بترجع دالة جديدة مربوطة بكائن ثابت، call و apply بتنادي فورًا بنفس الفكرة. البروتوتايب هو الكائن اللي بيورّث منه الكائن خصائصه، فلو مش لاقي الخاصية في الكائن نفسه بيدور عليها في Animal.prototype.",
 terms=[("this","إشارة للكائن اللي نادى الدالة."),("bind","تثبيت this في دالة جديدة."),("call / apply","تنفيذ الدالة فورًا بـ this محدد."),("prototype","الكائن اللي بيتورّث منه."),("strict mode","وضع بيخلي this في الدالة الحرة undefined.")],
 steps=["شوف الدالة بتتند إزاي.","لو هتبعتها كمتغير استخدم bind أو arrow.","استخدم prototype لإضافة دوال مشتركة.","اختبر القيمة اللي طلعت."],
 examples=[("this جوه كائن", r"""const counter = {
  n: 0,
  inc() {
    this.n += 1;
    return this.n;
  },
};
console.log(counter.inc(), counter.inc());"""),
 ("فقدان this و bind", r"""const user = {
  name: 'Ali',
  greet() {
    return 'أهلا ' + this.name;
  },
};
const g = user.greet;
console.log(g());
const bound = user.greet.bind(user);
console.log(bound());"""),
 ("البروتوتايب", r"""function Animal(name) {
  this.name = name;
}
Animal.prototype.speak = function () {
  return this.name + ' بيصوّت';
};
const cat = new Animal('قط');
console.log(cat.speak());
console.log(Object.getPrototypeOf(cat) === Animal.prototype);""")],
 mistakes=[("تمرير method كـ callback وتوقع this","this بتضيع. استخدم bind أو arrow."),("محاولة استخدام this في دالة سهمية كأنها خاصة بيها","الـ arrow بتاخد this من الخارج.")],
 task="عندك كائن حساب فيه رصيد ودالة بتزيده. خد الدالة كمتغير، اطبع نتيجة استدعائها بعد bind، وقارن بالاستدعاء العادي.",
 starter="const wallet = { balance: 100, add(n) { this.balance += n; return this.balance; } };\n",
 solution=r"""const wallet = { balance: 100, add(n) { this.balance += n; return this.balance; } };
const add = wallet.add.bind(wallet);
console.log(add(50));
console.log(wallet.balance);""",
 quiz=[("this في obj.method() بتشاور على؟",["الدالة","obj","window","undefined"],1,"الكائن اللي نادى."),("bind بترجع إيه؟",["رقم","دالة جديدة مربوطة","نص","undefined"],1,"دالة جديدة."),("الدالة السهمية this بتاعتها من؟",["من نفسها","من محيط الكتابة","من window دايمًا","مالهاش this خالص"],1,"من محيط الكتابة."),("البروتوتايب بيفيد بإيه؟",["نسخ الكود","مشاركة الخصائص والدوال","تسريع النص","حذف الخصائص"],1,"مشاركة الخصائص.")],
 summary=["this بتتحدد وقت التنفيذ.","bind بتحل مشكلة فقدان this.","البروتوتايب مصدر مشترك للخصائص."],
 homework="اعمل كائنات موظف بثلاث طرق (كائن حرفي، constructor، كلاس) واطبع اسم كل موظف بدالة مشتركة، ولاحظ الفرق في الكتابة.")
L['javascript_l15'] = dict(title='الكلاسات والوراثة و getter', minutes=30,
 objectives=["تكتب class بـ constructor ودوال.","تستخدم extends و super.","تستخدم getter و static."],
 intro="الكلاس طريقة منظمة لتعريف نوع بيانات مع دواله. تحت الغطا الكلاس بيستخدم البروتوتايب اللي اتعلمناه، فمفيش حاجة سحرية.",
 concept="class فيها constructor بيتنفذ عند new، ودوال بتتحط على prototype تلقائيًا. extends بتورّث من كلاس تاني، و super بتنادي الأب. getter خاصية بتتحسب عند القراءة زي obj.area بدون أقواس. static دالة على الكلاس نفسه مش على النسخة. الحقول الخاصة بتتكتب #name ومش تتقرأ من بره.",
 terms=[("class","قالب لتعريف كائن ودواله."),("constructor","دالة التشييد عند new."),("extends / super","الوراثة ومناداة الأب."),("getter","خاصية محسوبة عند القراءة."),("static","دالة تخص الكلاس نفسه.")],
 steps=["اكتب الكلاس والـ constructor.","ضيف الدوال.","ورّث بـ extends واستخدم super.","جرب getter و static."],
 examples=[("كلاس بسيط", r"""class Account {
  constructor(owner, balance) {
    this.owner = owner;
    this.balance = balance;
  }
  deposit(amount) {
    this.balance += amount;
    return this.balance;
  }
}
const acc = new Account('Ali', 100);
console.log(acc.deposit(50));"""),
 ("الوراثة و super", r"""class Animal {
  constructor(name) {
    this.name = name;
  }
  speak() {
    return this.name + ' بيصوّت';
  }
}
class Dog extends Animal {
  speak() {
    return super.speak() + ' (هوهوه)';
  }
}
console.log(new Dog('كلب').speak());"""),
 ("getter و static", r"""class Circle {
  constructor(r) {
    this.r = r;
  }
  get area() {
    return Math.round(Math.PI * this.r ** 2);
  }
  static unit(r) {
    return new Circle(r);
  }
}
console.log(new Circle(2).area);
console.log(Circle.unit(1).area);""")],
 mistakes=[("نسيان super في constructor الوارث","لازم super(...) قبل استخدام this."),("مناداة getter بأقواس","obj.area مش obj.area()، والـ getter مش دالة عادية.")],
 task="اعمل كلاس Employee فيه اسم وراتب، وكلاس Manager بيورث منه وبيضيف مكافأة. اطبع الراتب الكلي لكل واحد.",
 starter="",
 solution=r"""class Employee {
  constructor(name, salary) {
    this.name = name;
    this.salary = salary;
  }
  total() {
    return this.salary;
  }
}
class Manager extends Employee {
  constructor(name, salary, bonus) {
    super(name, salary);
    this.bonus = bonus;
  }
  total() {
    return super.total() + this.bonus;
  }
}
console.log(new Employee('Ali', 5000).total());
console.log(new Manager('Sara', 8000, 2000).total());""",
 quiz=[("constructor بيتنفذ امتى؟",["عند تعريف الكلاس","عند new","عند الطباعة","عند الحذف"],1,"عند new."),("super بتعمل إيه؟",["بتحذف الأب","بتنادي الأب","بتنسخ الكلاس","بتطبع"],1,"مناداة الأب."),("getter بيتقرأ إزاي؟",["obj.area()","obj.area","obj.get(area)","obj->area"],1,"بدون أقواس."),("static بتخص مين؟",["النسخة","الكلاس نفسه","الأب بس","window"],1,"الكلاس.")],
 summary=["class بتجمع البيانات والدوال.","extends و super للوراثة.","getter خاصية محسوبة و static تخص الكلاس."],
 homework="اعمل نظام حجز: كلاس Room فيه رقم وسعر، وكلاس Suite بيورث ويضيف خدمة، واطبع فاتورة لكل حجز مع ضريبة 14%.")
L['javascript_l16'] = dict(title='الأخطاء: try و catch و الأخطاء المخصصة', minutes=30,
 objectives=["تلتقط الأخطاء وتتعامل معاها.","تستخدم finally صح.","تعمل خطأ مخصص وتحقق من المدخلات."],
 intro="البرنامج المحترم مش اللي مابيغلطش، هو اللي بيمسك الغلط ويشرحه للمستخدم بدل ما يقع.",
 concept="try بيتنفذ، ولو حصل خطأ بيروح لـ catch ومعاه كائن الخطأ فيه name و message. finally بيتنفذ في كل الحالات (نجاح أو فشل). throw بيرمي خطأ بنفسك. تقدر تعمل كلاس بيورث من Error وتضيف حقول زي field. التحقق من المدخلات قبل الحساب أرخص وأوضح من إنك تسيب البرنامج يقع في نص الطريق.",
 terms=[("try / catch","محاولة والتقاط الخطأ."),("finally","كود بيتنفذ دائمًا."),("throw","رمي خطأ بنفسك."),("Error","الأب الأساسي للأخطاء."),("التحقق من المدخلات","التأكد من صحة البيانات قبل استخدامها.")],
 steps=["حط الكود اللي ممكن يغلط في try.","تعامل مع الخطأ في catch برسالة مفهومة.","استخدم finally للتنظيف.","ارمي خطأ مخصص لو الشرط مهم."],
 examples=[("try / catch / finally", r"""function parseAge(value) {
  try {
    const n = Number(value);
    if (Number.isNaN(n)) throw new Error('مش رقم');
    return n;
  } catch (e) {
    return 'خطأ: ' + e.message;
  } finally {
    console.log('خلصنا المحاولة');
  }
}
console.log(parseAge('20'));
console.log(parseAge('abc'));"""),
 ("خطأ مخصص", r"""class ValidationError extends Error {
  constructor(field) {
    super('الحقل غير صالح: ' + field);
    this.name = 'ValidationError';
    this.field = field;
  }
}
try {
  throw new ValidationError('email');
} catch (e) {
  console.log(e.name, e.field);
  console.log(e.message);
}"""),
 ("تحقق قبل التنفيذ", r"""function withdraw(balance, amount) {
  if (amount <= 0) throw new RangeError('المبلغ لازم يكون أكبر من صفر');
  if (amount > balance) throw new RangeError('الرصيد مش كفاية');
  return balance - amount;
}
console.log(withdraw(100, 30));
try {
  withdraw(100, 300);
} catch (e) {
  console.log(e.name + ': ' + e.message);
}""")],
 mistakes=[("كاتش فاضي بيخفي الخطأ","على الأقل اطبع أو سجّل الخطأ، وإلا هتفضل تدور على السبب ساعات."),("الاعتقاد إن finally بيتنفذ في النجاح بس","finally بيتنفذ في الحالتين.")],
 task="اكتب دالة بتحسب متوسط مصفوفة درجات، وبترمي خطأ لو المصفوفة فاضية، واستدعيها في try/catch.",
 starter="",
 solution=r"""function average(grades) {
  if (grades.length === 0) throw new Error('مفيش درجات');
  return grades.reduce((s, g) => s + g, 0) / grades.length;
}
console.log(average([10, 20, 30]));
try {
  average([]);
} catch (e) {
  console.log('خطأ: ' + e.message);
}""",
 quiz=[("catch بياخد إيه؟",["نص","كائن الخطأ","رقم","مصفوفة"],1,"كائن فيه name و message."),("finally بيتنفذ امتى؟",["في النجاح بس","في الفشل بس","في الحالتين","ولا مرة"],2,"دايمًا."),("throw بيعمل إيه؟",["يطبع","يرمي خطأ","يحذف","يوقف الملف للأبد"],1,"يرمي خطأ."),("ليه نتحقق من المدخلات الأول؟",["أسرع وأوضح","عشان الكود يطول","عشان الأخطاء تختفي","مش مهم"],0,"أوضح وأرخص.")],
 summary=["try/catch بتمسك الأخطاء و finally بيتنفذ دايمًا.","throw + كلاس من Error يعملوا أخطاء واضحة.","التحقق من المدخلات يمنع أخطاء أكبر."],
 homework="اعمل دالة تحويل عملة: تتحقق إن المبلغ رقم موجب وإن العملة مدعومة، وترمي خطأ مخصص برسالة عربي واضحة لو الشرط اتكسر.")
