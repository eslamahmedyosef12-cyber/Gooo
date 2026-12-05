# -*- coding: utf-8 -*-
import sys,os
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from _common import mk,q
L={}
L['css_l9']=mk(title='الوحدات: px و rem و % و vh و calc',
 intro="نفس المقاس ممكن يتكتب بخمس طرق، وكل طريقة بتتصرف مختلف لما الشاشة تتغير. اختيار الوحدة الصح هو الفرق بين تصميم ثابت وتصميم مرن.",
 concept="px وحدة ثابتة ومش بتتأثر بإعدادات المستخدم. rem بتتبع حجم خط الجذر (html) فلو المستخدم كبّر الخط في المتصفح كل حاجة تكبر معاه — ده الأفضل للنصوص. em بتتبع حجم خط الأب فتتراكم. % بتتبع الأب في العرض والطول. vh و vw نسبة من ارتفاع وعرض الشاشة (100vh = الشاشة كاملة). calc بتخلط وحدات مختلفة وتحسبها وقت العرض.",
 terms=[("px","بكسل ثابت."),("rem","نسبة من حجم خط الجذر."),("em","نسبة من حجم خط الأب."),("%","نسبة من حجم الأب."),("vh / vw","نسبة من ارتفاع/عرض الشاشة."),("calc","حساب بين وحدات مختلفة.")],
 steps=["استخدم rem للنصوص.","% للعروض المرنة.","vh للأقسام اللي تاخد الشاشة.","calc لما تحتاج تطرح مساحة ثابتة."],
 examples=[("نفس المقاس بوحدات مختلفة", r""".box-px { width: 200px; font-size: 16px; }
.box-rem { width: 12.5rem; font-size: 1rem; }
.box-pct { width: 50%; font-size: 1rem; }"""),
 ("ارتفاع الشاشة و calc", r""".hero { height: 100vh; padding: 2rem; }
.with-header { height: calc(100vh - 64px); }
.half { width: calc(50% - 1rem); }"""),
 ("rem مع حجم خط الجذر", r"""html { font-size: 16px; }
.card { padding: 1.5rem; }
.card h2 { font-size: 1.5rem; }
.small { font-size: 0.875rem; }""")],
 mistakes=[("استخدام px لكل حاجة","التصميم مش بيتفاعل مع إعدادات المستخدم ولا الشاشات."),("em متداخل بدون حساب","الحجم بيتراكم جوه بعضه فيطلع أكبر من المتوقع.")],
 task="اعمل تخطيط صفحة: هيدر بارتفاع ثابت 64px، وقسم رئيسي بياخد باقي الشاشة، بخط 1rem.",
 starter="",
 solution=r""".header { height: 64px; }
.main { min-height: calc(100vh - 64px); font-size: 1rem; }""",
 quiz=[("أنسب وحدة للنصوص؟",["px","rem","vh","%"],1,"rem."),("100vh معناها؟",["100 بكسل","ارتفاع الشاشة كامل","عرض الشاشة","حجم الخط"],1,"ارتفاع الشاشة."),("calc بتفيد في؟",["حساب وحدات مختلفة","تغيير اللون","الحركة","الخط"],0,"خلط الوحدات."),("em بتتبع إيه؟",["حجم خط الأب","الشاشة","الجذر","العرض"],0,"حجم خط الأب.")],
 summary=["rem للنصوص، % للعروض، vh للأقسام الكاملة.","calc بتحل مشاكل المساحات الثابتة.","px للحدود والتفاصيل الدقيقة بس."],
 homework="حوّل صفحة قديمة كلها px إلى rem و % و vh، واكتب قبل وبعد في تعليق، وجرب تكبير الخط في المتصفح.",
 objectives=["تفرّق بين الوحدات.","تستخدم calc صح.","تبني تخطيط مرن."])
L['css_l10']=mk(title='الحركة: transition و transform و animation',
 intro="الحركة مش زينة: هي اللي بتقول للمستخدم إيه اللي اتغير. حركة سريعة ومدروسة بتخلي التطبيق يبان احترافي، وحركة زيادة بتخليه بطيء ومزعج.",
 concept="transition بتعمل انتقال ناعم بين قيمتين لما يحصل تغيير (زي hover)، وبتاخد الخاصية والمدة والمنحنى والتأخير. transform بتحرك أو تكبّر أو تدوّر العنصر بدون ما تأثر على مكانه في التخطيط. animation مع @keyframes بتعمل حركة متعددة المراحل وتتكرر. استخدم transform و opacity لأنهم أسرع في الأداء من تغيير width أو top.",
 terms=[("transition","انتقال ناعم بين قيمتين."),("transform","تحريك/تكبير/تدوير العنصر."),("animation","حركة متعددة المراحل."),("@keyframes","تعريف مراحل الحركة."),("ease-in-out","منحنى سرعة ناعم في الطرفين.")],
 steps=["حدد الخاصية اللي هتتغير.","حط transition على العنصر.","استخدم transform للحركة.","عرّف @keyframes للحركات المتكررة."],
 examples=[("transition على hover", r""".btn { background: #4f46e5; transition: background 0.2s ease-in-out; }
.btn:hover { background: #3730a3; }"""),
 ("transform للبطاقة", r""".card { transition: transform 0.25s ease, box-shadow 0.25s ease; }
.card:hover { transform: translateY(-6px) scale(1.02); box-shadow: 0 12px 24px rgba(0,0,0,.18); }"""),
 ("حركة متكررة بـ keyframes", r"""@keyframes pulse {
  from { opacity: 1; transform: scale(1); }
  to { opacity: 0.6; transform: scale(1.08); }
}
.dot { animation: pulse 1.2s ease-in-out infinite alternate; }""")],
 mistakes=[("تحريك width و top","أبطأ بكتير من transform. حرك بـ transform."),("مدة طويلة جدًا","أي حركة فوق 400ms بتحس إن التطبيق بطيء.")],
 task="اعمل زرار بيتحرك لفوق 4 بكسل ويكبّر شوية عند المرور عليه، في 200 ملي ثانية.",
 starter="",
 solution=r""".btn { transition: transform 0.2s ease; }
.btn:hover { transform: translateY(-4px) scale(1.03); }""",
 quiz=[("transition بتعمل إيه؟",["انتقال ناعم بين قيمتين","تحذف العنصر","تغيّر التخطيط","تكبر الخط"],0,"انتقال ناعم."),("أسرع خاصية للحركة؟",["width","top","transform","margin"],2,"transform."),("animation محتاجة إيه؟",["@keyframes","float","flex","grid"],0,"keyframes."),("أحسن مدة لحركة زرار؟",["2 ثانية","200 مللي","5 ثواني","بدون مدة"],1,"حوالي 200ms.")],
 summary=["transition للتغييرات البسيطة.","transform أسرع من تغيير المقاسات.","animation + @keyframes للحركات المتكررة."],
 homework="اعمل مؤشر تحميل (spinner) بـ @keyframes، وحدد المدة والمنحنى، واشرح كل سطر.",
 objectives=["تستخدم transition و transform.","تعمل حركة متكررة.","تعرف الحركة السريعة الأداء."])
L['css_l11']=mk(title='الحالات: hover و focus و active وغيرها',
 intro="الصفحة مش صورة ثابتة: المستخدم بيقف بالماوس، يضغط، يكتب، ويستخدم الكيبورد. الحالات دي بتخلي العنصر يوضّح إنه متفاعل، وإنه مقفول، وإنه عليه التركيز.",
 concept=":hover لما الماوس فوق العنصر، :focus لما ياخد التركيز، :focus-visible لما التركيز يبان للمستخدم بالكيبورد بس، :active وقت الضغط، :disabled للعناصر المقفولة، و :checked للـ checkbox. :focus لازم يبقى ظاهر وواضح — ده شرط أساسي لإمكانية الوصول.",
 terms=[(":hover","لما الماوس فوق العنصر."),(":focus","لما العنصر ياخد التركيز."),(":focus-visible","تركيز ظاهر للكيبورد."),(":active","وقت الضغط."),(":disabled","عنصر مقفول.")],
 steps=["حط الحالة بعد القاعدة الأساسية.","جرّب hover و focus.","خلي حلقة التركيز واضحة.","ماتشيلش outline بدون بديل."],
 examples=[("حالات الزرار", r""".btn { background: #4f46e5; color: #fff; }
.btn:hover { background: #4338ca; }
.btn:active { transform: translateY(1px); }
.btn:focus-visible { outline: 3px solid #a5b4fc; outline-offset: 2px; }
.btn:disabled { opacity: 0.5; cursor: not-allowed; }"""),
 ("حالة الحقل والخطأ", r"""input { border: 1px solid #cbd5e1; }
input:focus { border-color: #4f46e5; box-shadow: 0 0 0 3px rgba(79,70,229,.2); }
input:disabled { background: #f1f5f9; }"""),
 ("checkbox مخصص بـ checked", r"""input[type="checkbox"] { accent-color: #4f46e5; }
input[type="checkbox"]:checked + label { font-weight: 700; }""")],
 mistakes=[("إزالة outline","بيخلي الكيبورد مستحيل استخدامه. استبدله بحلقة واضحة."),("الاعتماد على hover بس","الموبايل مفيهوش hover، فلازم الحالات تشتغل باللمس والتركيز كمان.")],
 task="اعمل رابط بلون عادي، ولون مختلف عند hover، وحلقة تركيز واضحة عند الكيبورد.",
 starter="",
 solution=r"""a { color: #1d4ed8; }
a:hover { color: #1e40af; text-decoration: underline; }
a:focus-visible { outline: 3px solid #93c5fd; outline-offset: 2px; }""",
 quiz=[(":focus معناها؟",["الماوس فوق","العنصر واخد تركيز","العنصر مقفول","العنصر مخفي"],1,"تركيز."),("ليه مانشيلش outline؟",["عشان إمكانية الوصول","عشان السرعة","عشان اللون","مش مهم"],0,"الوصول بالكيبورد."),(":disabled بتعمل إيه؟",["تخفي","تظهر إن العنصر مقفول","تحرك","تكبر"],1,"عنصر مقفول."),("hover مش كفاية ليه؟",["الموبايل مفيهوش ماوس","بطيء","مش مدعوم","بيغيّر اللون"],0,"اللمس.")],
 summary=["الحالات بتوضّح التفاعل.",":focus-visible ضرورية للكيبورد.","الموبايل محتاج بديل لـ hover."],
 homework="اعمل فورم فيه 3 حقول: واحد عادي، واحد عليه خطأ، وواحد مقفول، واعمل حالة تركيز واضحة للكل.",
 objectives=["تستخدم حالات CSS.","تحافظ على حلقة تركيز واضحة.","تعرف حدود hover."])
L['css_l12']=mk(title='العناصر الزائفة ::before و ::after',
 intro="محتاج تضيف أيقونة أو خط فاصل أو علامة من غير ما تزوّد عنصر HTML؟ العناصر الزائفة بتعملهالك من غير ما تلوّث الصفحة بعناصر زيادة.",
 concept="::before و ::after بيضيفوا محتوى قبل أو بعد محتوى العنصر، ولازم يكون لهم content (حتى content: ''). بيرثوا ستايل العنصر، وبيتصرفوا كعنصر inline افتراضيًا. ::first-line و ::selection بيستهدفوا أجزاء من النص. الأداة دي أساس أيقونات CSS والشارات والفواصل الزخرفية.",
 terms=[("::before","محتوى قبل العنصر."),("::after","محتوى بعد العنصر."),("content","النص أو الرمز اللي بيتضاف."),("::selection","النص المحدد."),("::first-line","أول سطر من النص.")],
 steps=["حدد العنصر.","ضيف ::before مع content.","حدد position والحجم.","اختبر إنه مش بيأثر على القراءة."],
 examples=[("شارة إشعار", r""".bell { position: relative; }
.bell::after {
  content: "3";
  position: absolute;
  top: -6px; right: -6px;
  background: #ef4444; color: #fff;
  border-radius: 999px; padding: 0 6px; font-size: 12px;
}"""),
 ("أيقونة من رمز نصي", r""".done::before { content: "✔"; color: #16a34a; margin-inline-end: 6px; }
.warn::before { content: "⚠"; color: #f59e0b; margin-inline-end: 6px; }"""),
 ("تحديد النص وأول سطر", r"""p::first-line { font-weight: 700; }
::selection { background: #c7d2fe; color: #1e1b4b; }""")],
 mistakes=[("نسيان content","العنصر الزائف مش هيظهر خالص."),("استخدام ::before لنص مهم للقارئ","قارئات الشاشة ممكن ماتقراهوش. النص المهم يبقى في HTML.")],
 task="اعمل فاصل زخرفي بين قسمين باستخدام ::before مع خط أفقي، وحدد لونه وسماكته.",
 starter="",
 solution=r""".section + .section::before {
  content: "";
  display: block;
  height: 2px; background: #e2e8f0; margin: 24px 0;
}""",
 quiz=[("::before محتاج إيه؟",["content","color","width","grid"],0,"content."),("::after بيضيف المحتوى فين؟",["قبل","بعد","فوق","جوه الأب"],1,"بعد العنصر."),("::selection بتستهدف إيه؟",["النص المحدد","أول سطر","الرابط","الصورة"],0,"التحديد."),("ليه مانحطش نص مهم في ::before؟",["قارئات الشاشة ممكن تتجاهله","بطيء","مش مدعوم","بيغيّر اللون"],0,"إمكانية الوصول.")],
 summary=["::before/::after للإضافة بدون HTML زيادة.","content شرط الظهور.","النص المهم يبقى في HTML."],
 homework="اعمل قائمة مهام فيها علامة ✔ للعناصر المكتملة بـ ::before، وتأكد إن القارئ الصوتي لسه بيقرا النص.",
 objectives=["تستخدم العناصر الزائفة.","تعمل شارات وأيقونات CSS.","تحافظ على إمكانية الوصول."])
L['css_l13']=mk(title='التمركز: position و z-index',
 intro="عايز عنصر يفضل فوق الصفحة وانت بتعمل سكرول، أو عنصر صغير في ركن الكارت؟ ده شغل position. وفهمه غلط بيعمل تخطيطات مكسورة.",
 concept="static هو الوضع العادي. relative بيزحزح العنصر من مكانه وبيبقى مرجع للأبناء. absolute بيتشال من التخطيط ويتموضع بالنسبة لأقرب أب عنده position غير static. fixed بيتموضع بالنسبة للشاشة ويفضل ثابت مع السكرول. sticky بيتصرف عادي لحد ما توصل لنقطة معينة فيثبت. z-index بيرتب الطبقات — بس بيشتغل بس على العناصر اللي position مش static (أو flex/grid children).",
 terms=[("position","طريقة تموضع العنصر."),("absolute","خارج التخطيط، نسبة للأب."),("fixed","ثابت على الشاشة."),("sticky","يثبت عند نقطة."),("z-index","ترتيب الطبقات.")],
 steps=["حدد العنصر اللي عايز تحرّكه.","خلي الأب position: relative.","حط الابن absolute مع top/right.","استخدم z-index لو فيه تراكب."],
 examples=[("شارة في ركن الكارت", r""".card { position: relative; padding: 16px; }
.badge { position: absolute; top: 8px; right: 8px; background: #16a34a; color: #fff; }"""),
 ("هيدر ثابت مع السكرول", r""".topbar { position: sticky; top: 0; z-index: 10; background: #fff; box-shadow: 0 2px 6px rgba(0,0,0,.08); }"""),
 ("طبقات فوق بعضها", r""".overlay { position: fixed; inset: 0; background: rgba(0,0,0,.5); z-index: 100; }
.modal { position: fixed; inset: 20% 10%; background: #fff; z-index: 101; }""")],
 mistakes=[("absolute بدون أب relative","العنصر بيطير لأقرب أب أو للصفحة، وده مصدر أغلب مشاكل التموضع."),("z-index عالي جدًا لكل حاجة","بيخلي ترتيب الطبقات فوضى. استخدم قيم منظمة.")],
 task="اعمل صورة منتج عليها شارة خصم في الركن العلوي الأيمن.",
 starter="",
 solution=r""".product { position: relative; }
.discount { position: absolute; top: 10px; right: 10px; background: #dc2626; color: #fff; padding: 4px 8px; border-radius: 6px; }""",
 quiz=[("absolute بيتموضع بالنسبة لمين؟",["أقرب أب غير static","الصفحة دايمًا","الشاشة","الجسم"],0,"أقرب أب غير static."),("fixed بيفضل ثابت مع إيه؟",["السكرول","الماوس","اللمس","الخط"],0,"السكرول."),("sticky بيعمل إيه؟",["يثبت عند نقطة","يختفي","يكبر","يدور"],0,"يثبت."),("z-index بيشتغل على position إيه؟",["static","غير static","مفيش","كل حاجة"],1,"غير static.")],
 summary=["relative بيبقى مرجع للأبناء.","absolute للعناصر الصغيرة جوه حاوية.","sticky للهيدر والقوائم."],
 homework="اعمل مودال (نافذة) فوق طبقة معتمة، واشرح كل خاصية استخدمتها في التموضع.",
 objectives=["تستخدم position صح.","تتحكم في الطبقات.","تعمل شارات ومودالات."])
L['css_l14']=mk(title='التدرجات والظلال والأشكال',
 intro="شوية تفاصيل صغيرة بتفرق كتير: تدرج لوني في الهيدر، ظل ناعم تحت الكارت، وزوايا مدورة صح. دي الحاجات اللي بتخلي التصميم يبان معمول بعناية.",
 concept="linear-gradient بيعمل تدرج في اتجاه، radial-gradient من المركز للخارج. box-shadow بياخد الإزاحة الأفقية والرأسية والتمويه والانتشار واللون، وممكن يكون متعدد بفواصل. border-radius بيدوّر الزوايا، ولو حطيت قيمة كبيرة بتعمل دايرة. filter بيعدّل الصورة (blur، grayscale، brightness)، و clip-path بيقص العنصر بشكل مخصص.",
 terms=[("linear-gradient","تدرج لوني في اتجاه."),("box-shadow","ظل حول العنصر."),("border-radius","تدوير الزوايا."),("filter","تعديل بصري زي blur."),("clip-path","قص العنصر بشكل.")],
 steps=["اختار اللونين للتدرج.","حدد الظل بخفة.","استخدم نصف قطر مناسب.","اختبر الشكل على أحجام مختلفة."],
 examples=[("تدرج في الهيدر", r""".hero {
  background: linear-gradient(135deg, #4f46e5, #06b6d4);
  color: #fff; padding: 32px; border-radius: 16px;
}"""),
 ("ظل ناعم على الكارت", r""".card { background: #fff; border-radius: 12px; box-shadow: 0 1px 2px rgba(0,0,0,.06), 0 8px 24px rgba(0,0,0,.10); }"""),
 ("دايرة وصورة معدّلة", r""".avatar { width: 64px; height: 64px; border-radius: 50%; object-fit: cover; }
.avatar.dim { filter: grayscale(1) brightness(0.9); }""")],
 mistakes=[("ظلال قوية جدًا","الظل الشديد بيبني إحساس بالقدم. خليه ناعم."),("تدرج بين لونين متشابهين جدًا","الفرق بيبان باهت. اختار لونين فيهم تباين.")],
 task="اعمل كارت بزوايا مدورة 12px وظل ناعم وتدرج في شريطه العلوي.",
 starter="",
 solution=r""".card { border-radius: 12px; box-shadow: 0 4px 16px rgba(0,0,0,.08); overflow: hidden; }
.card-top { height: 6px; background: linear-gradient(90deg, #4f46e5, #06b6d4); }""",
 quiz=[("linear-gradient بيعمل إيه؟",["تدرج لوني","ظل","قص","تدوير"],0,"تدرج."),("box-shadow بتعمل إيه؟",["ظل","حركة","حدود","خط"],0,"ظل."),("دايرة كاملة بـ border-radius؟",["50%","12px","4px","0"],0,"50%."),("filter بيعدّل إيه؟",["مظهر الصورة","التخطيط","النص","الروابط"],0,"المظهر.")],
 summary=["التدرجات بتضيف عمق للتصميم.","الظل الخفيف أنضف من الشديد.","border-radius و clip-path للأشكال."],
 homework="اعمل أفاتار مدوّر بصورة، ولو مفيش صورة يظهر حرف أول الاسم بخلفية متدرجة، واشرح كل سطر.",
 objectives=["تستخدم التدرجات.","تعمل ظلال ناعمة.","تصمم أشكال بسيطة."])
L['css_l15']=mk(title='متغيرات CSS والوضع الليلي',
 intro="لو غيرت اللون الأساسي في 40 مكان، هتتعب. المتغيرات بتخليك تغيّره من مكان واحد، وتخلي الوضع الليلي سهل جدًا.",
 concept="المتغير في CSS بيتعرّف بـ --name جوه :root (أو أي عنصر) وبيتستخدم بـ var(--name) مع قيمة احتياطية اختيارية var(--x, #000). المتغيرات بتتورّث، فلو عرّفتها على عنصر بتوصل لكل أبنائه. الوضع الليلي بيتعمل بتغيير قيم المتغيرات نفسها جوه media (prefers-color-scheme) أو كلاس على body، من غير ما تكرر أي قاعدة.",
 terms=[("--name","تعريف متغير."),("var()","استخدام المتغير."),(":root","أعلى عنصر في الصفحة."),("prefers-color-scheme","تفضيل المستخدم للوضع الليلي."),("inherit","الوراثة.")],
 steps=["عرّف الألوان في :root.","استخدم var() في القواعد.","ضيف بلوك للوضع الليلي.","غيّر القيم بس، مش القواعد."],
 examples=[("متغيرات الألوان", r""":root {
  --primary: #4f46e5;
  --text: #0f172a;
  --bg: #ffffff;
}
body { background: var(--bg); color: var(--text); }
.btn { background: var(--primary); }"""),
 ("وضع ليلي بتغيير القيم", r""":root { --bg: #ffffff; --text: #0f172a; }
@media (prefers-color-scheme: dark) {
  :root { --bg: #0b1220; --text: #e2e8f0; }
}
body { background: var(--bg); color: var(--text); }"""),
 ("قيمة احتياطية", r""".card { border: 1px solid var(--border, #e2e8f0); padding: var(--gap, 16px); }""")],
 mistakes=[("تسمية غامضة","--c1 و --c2 مش بيقولوا حاجة. سمّي بالدور: --color-primary."),("نسيان القيمة الاحتياطية في مكتبات مشتركة","لو المتغير مش معرّف، العنصر بيبان بدون ستايل.")],
 task="عرّف 3 متغيرات (لون أساسي، خلفية، نص) واستخدمهم في body وزرار، وضيف وضع ليلي.",
 starter="",
 solution=r""":root { --primary: #4f46e5; --bg: #fff; --text: #0f172a; }
@media (prefers-color-scheme: dark) { :root { --bg: #0b1220; --text: #e2e8f0; } }
body { background: var(--bg); color: var(--text); }
.btn { background: var(--primary); }""",
 quiz=[("المتغير بيتعرّف بـ؟",["--name","$name","var-name","@name"],0,"--."),("الاستخدام بـ؟",["var(--name)","$name","--name","get(name)"],0,"var()."),("المتغيرات بتتورّث؟",["أيوه","لأ","أحيانًا","بس في grid"],0,"أيوه."),("الوضع الليلي بيتعمل إزاي؟",["تغيير قيم المتغيرات","نسخة تانية من كل قاعدة","حذف الألوان","تكبير الخط"],0,"تغيير القيم.")],
 summary=["المتغيرات بتقلل التكرار.","الوضع الليلي بتغيير قيم بس.","var() بتدعم قيمة احتياطية."],
 homework="حوّل صفحة فيها 5 ألوان ثابتة لمتغيرات، وضيف وضع ليلي، وقارن عدد الأسطر قبل وبعد.",
 objectives=["تعرف المتغيرات.","تعمل ثيم ليلي.","تنظّم الألوان."])
L['css_l16']=mk(title='مشروع نهائي: نظام تصميم صغير (Design System)',
 intro="في الشغل الحقيقي مش بتكتب ستايل لكل صفحة من الأول. بتعمل نظام تصميم: ألوان ومسافات وخطوط وأزرار وكروت، وكل الصفحات بتستخدمه. ده المشروع النهائي للكورس.",
 concept="نظام التصميم = طبقات: (1) رموز (tokens) للألوان والمسافات والخطوط في :root، (2) مكوّنات أساسية: زرار، حقل، كارت، تنبيه، (3) أدوات مساعدة صغيرة، (4) قواعد عامة للصفحة. كل مكوّن بيستخدم الرموز بس، فلو غيّرت رمز واحد النظام كله يتغير. وبنكتب المكوّنات بحيث تشتغل في الوضعين الفاتح والليلي، وتدعم focus للكيبورد، وأحجام مختلفة للأزرار.",
 terms=[("design tokens","قيم موحدة للألوان والمسافات."),("component","مكوّن قابل لإعادة الاستخدام."),("variant","نسخة من المكوّن (primary/ghost)."),("utility","كلاس مساعد صغير."),("scale","سلم ثابت للمسافات.")],
 steps=["اكتب الرموز في :root.","اعمل مكوّن الزرار بكل حالاته.","اعمل الكارت والحقل والتنبيه.","ركّب صفحة كاملة من المكوّنات دي."],
 examples=[("الطبقة الأولى: الرموز", r""":root {
  --color-primary: #4f46e5;
  --color-primary-weak: #eef2ff;
  --color-danger: #dc2626;
  --color-text: #0f172a;
  --color-bg: #ffffff;
  --space-1: 4px; --space-2: 8px; --space-3: 16px; --space-4: 24px;
  --radius: 10px;
  --shadow: 0 6px 20px rgba(15,23,42,.08);
}"""),
 ("الطبقة الثانية: زرار وكارت وحقل", r""".btn { background: var(--color-primary); color: #fff; padding: var(--space-2) var(--space-3); border-radius: var(--radius); border: 0; cursor: pointer; }
.btn:focus-visible { outline: 3px solid var(--color-primary-weak); outline-offset: 2px; }
.btn--ghost { background: transparent; color: var(--color-primary); border: 1px solid var(--color-primary); }
.card { background: var(--color-bg); border-radius: var(--radius); box-shadow: var(--shadow); padding: var(--space-3); }
.field { width: 100%; padding: var(--space-2); border: 1px solid #cbd5e1; border-radius: var(--radius); }
.alert--danger { background: #fef2f2; color: var(--color-danger); padding: var(--space-2) var(--space-3); border-radius: var(--radius); }"""),
 ("الطبقة الثالثة: صفحة مركّبة", r""".page { max-width: 720px; margin: 0 auto; padding: var(--space-4); }
.row { display: flex; gap: var(--space-2); align-items: center; }
.stack > * + * { margin-top: var(--space-3); }
@media (prefers-color-scheme: dark) {
  :root { --color-bg: #0b1220; --color-text: #e2e8f0; --color-primary-weak: #1e1b4b; }
}""")],
 mistakes=[("استخدام ألوان مباشرة جوه المكوّنات","بيكسر النظام. كل لون يبقى رمز."),("نسيان حالات الزرار","الزرار لازم يبقى له hover و focus و disabled ونسخة ghost.")],
 task="كمّل النظام: ضيف تنبيه نجاح (success) وتنبيه تحذير (warning)، ونسخة زرار كبيرة، وتأكد إن كل الألوان رموز.",
 starter="",
 solution=r""".alert--success { background: #ecfdf5; color: #047857; padding: var(--space-2) var(--space-3); border-radius: var(--radius); }
.alert--warning { background: #fffbeb; color: #b45309; padding: var(--space-2) var(--space-3); border-radius: var(--radius); }
.btn--lg { padding: var(--space-3) var(--space-4); font-size: 1.125rem; }""",
 quiz=[("أول طبقة في النظام؟",["الرموز","الأزرار","الصفحة","الخطوط"],0,"الرموز."),("ليه الرموز مفيدة؟",["تغيير واحد يغيّر النظام","بتسرّع الصفحة","بتقلل الملفات","بتخفي الأخطاء"],0,"تغيير مركزي."),("variant معناه؟",["نسخة من المكوّن","لون جديد","صفحة","خطأ"],0,"نسخة."),("أهم حالة للزرار للوصول؟",["focus-visible","hover","active","visited"],0,"focus-visible.")],
 summary=["نظام تصميم = رموز + مكوّنات + أدوات.","المكوّنات بتستخدم الرموز بس.","الوضع الليلي جزء من النظام من الأول."],
 homework="ابني صفحة كاملة (هيدر، كارت منتج، فورم، تنبيه) بنظام تصميمك، وحوّلها للوضع الليلي، واكتب شرح كل طبقة في تعليق.",
 objectives=["تبني نظام تصميم صغير.","تفصل الرموز عن المكوّنات.","تدعم الوضعين الفاتح والليلي."])
