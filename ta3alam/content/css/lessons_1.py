# -*- coding: utf-8 -*-
import importlib.util as _u, os as _o
_s=_u.spec_from_file_location('h1',_o.path.join(_o.path.dirname(__file__),'..','html','lessons_1.py'));_m=_u.module_from_spec(_s);_s.loader.exec_module(_m)
mk=_m.mk
L={}
def q(a,b,i,e): return (a,b,i,e)
L['css_l1']=mk('إيه هو CSS وإزاي نكتب أول قاعدة',
 "HTML بيبني الهيكل، وCSS هو اللي بيلبّسه: ألوان وخطوط ومسافات.",
 "قاعدة CSS = محدد (Selector) + كتلة بين أقواس فيها خصائص: property: value;. المحدد بيقول على أنهي عنصر، والخصائص بتقول إيه التغيير.",
 [("Selector","بيحدد العناصر المستهدفة."),("Property","الخاصية زي color."),("Value","قيمتها زي red.")],
 ["اختار العنصر.","اكتب خاصية وقيمة.","شوف التغيير في المعاينة."],
 [("أول قاعدة","h1 {\n  color: #5148c8;\n  text-align: center;\n}\n\np {\n  font-size: 18px;\n  line-height: 1.8;\n}")],
 {"أول قاعدة":"العناوين h1 بتبقى بنفسجي ومتوسطة، والفقرات بخط 18 بكسل وتباعد أسطر مريح."},
 [("نسيان ;","الخاصية اللي بعدها ممكن ماتشتغلش."),("خطأ في اسم الخاصية","colour مش color.")],
 "خلي كل الفقرات لونها رمادي غامق وحجمها 17px.","p {\n}","p {\n  color: #333;\n  font-size: 17px;\n}",
 [q("إيه شكل القاعدة؟",["selector { property: value; }","selector ( property = value )","property -> value","<css>"],0,"قاعدة بأقواس."),q("خاصية لون النص؟",["text-color","color","font-color","fg"],1,"color."),q("الفاصلة بين الخصائص؟",[";",",",".",":"],0,"semicolon."),q("المحدد h1 بيستهدف؟",["كل العناوين h1","كل الصفحة","الفقرات","الصور"],0,"عناصر h1.")],
 ["CSS للتنسيق.","قاعدة = محدد + خصائص.","كل خاصية تنتهي بـ ;."],"نسّق صفحة بسيطة بلونين وخط واحد.",
 ["تكتب قاعدة CSS.","تفهم المحدد والخاصية.","تتجنب أخطاء الصياغة."])
L['css_l2']=mk('المحددات: class وid وغيرها',
 "مش كل الفقرات لازم تتنسق زي بعض. المحددات بتخليك تختار بدقة.",
 "المحدد بالوسم: p. بالكلاس: .card (قابل للتكرار). بالـid: #main (مرة واحدة). الأحفاد: nav a. التجميع: h1, h2. حالات: a:hover. الأولوية (Specificity): id أقوى من class أقوى من وسم.",
 [("class","اسم قابل للتكرار."),("id","اسم فريد."),("Specificity","قوة المحدد عند التعارض.")],
 ["حط class في HTML.","استهدفه بنقطة.","استخدم :hover للتفاعل."],
 [("محددات مختلفة","p { color: #444; }\n.note { background: #fff7d6; padding: 8px; }\n#title { font-size: 28px; }\nnav a { text-decoration: none; }\nnav a:hover { color: #e63946; }\nh2, h3 { margin-top: 24px; }\nli:first-child { font-weight: bold; }")],
 {"محددات مختلفة":"فقرات رمادية، عنصر .note بخلفية صفراء فاتحة، عنوان #title كبير، روابط القايمة بدون خط وتحمر عند اللمس، وأول عنصر قايمة غامق."},
 [("استخدام id لكل حاجة","class أفضل للتكرار."),("!important في كل مكان","بيبوظ التحكم، استخدم محدد أدق.")],
 "اعمل class اسمه .warning بلون أحمر وخلفية وردية.",".warning {\n}",".warning {\n  color: #b00020;\n  background: #ffe3e8;\n}",
 [q("محدد الكلاس يبدأ بـ؟",[".","#","@","&"],0,"نقطة."),q("الأقوى؟",["وسم","class","id","كلهم سواء"],2,"id."),q("a:hover؟",["رابط عند مرور الماوس","كل الروابط","رابط مزار","رابط معطل"],0,"hover."),q("h2, h3 معناها؟",["الاتنين","h2 جوا h3","h2 أو h3","خطأ"],0,"تجميع.")],
 ["class للتكرار وid للفريد.","الأحفاد بمسافة.","الأولوية: id > class > وسم."],"نسّق قايمة تنقل بـ hover.",
 ["تختار العناصر بدقة.","تفهم الأولوية.","تستخدم الحالات."])
L['css_l3']=mk('الألوان والخطوط والصندوق (Box Model)',
 "كل عنصر في الويب صندوق. فهم الصندوق هو أهم مفتاح في CSS.",
 "الصندوق: content جواه padding (مسافة داخلية) ثم border (إطار) ثم margin (مسافة خارجية). box-sizing: border-box بيخلي width تشمل الـpadding والإطار. الألوان: hex و rgb و hsl. الخطوط: font-family, font-size, font-weight.",
 [("padding","مسافة داخل الصندوق."),("margin","مسافة خارج الصندوق."),("border-box","العرض يشمل الحشو والإطار.")],
 ["حط box-sizing لكل العناصر.","اضبط padding وborder.","استخدم rem للأحجام."],
 [("كارت بصندوق صحيح","* { box-sizing: border-box; }\n.card {\n  width: 280px;\n  padding: 16px;\n  margin: 12px auto;\n  border: 2px solid #5148c8;\n  border-radius: 14px;\n  background: hsl(245 60% 97%);\n  font-family: Tahoma, sans-serif;\n  font-size: 1rem;\n  box-shadow: 0 4px 14px rgba(0,0,0,.12);\n}")],
 {"كارت بصندوق صحيح":"كارت عرضه 280px بالظبط (حتى مع padding وإطار) بحواف مدورة وظل خفيف، ومتوسّط أفقيًا."},
 [("نسيان box-sizing","العرض بيكبر عن المتوقع."),("margin بدل padding","margin بره الإطار ومش بيظهر بلون الخلفية.")],
 "اعمل .btn بحشو 10px 20px وحواف مدورة 999px وخلفية بنفسجي.",".btn {\n}",".btn {\n  padding: 10px 20px;\n  border-radius: 999px;\n  background: #5148c8;\n  color: #fff;\n  border: 0;\n}",
 [q("المسافة الداخلية؟",["margin","padding","border","gap"],1,"padding."),q("border-box؟",["العرض يشمل الحشو والإطار","يخفي","يلون","يكبر"],0,"يشمل."),q("وحدة نسبية لحجم الخط الجذر؟",["px","rem","pt","cm"],1,"rem."),q("border-radius؟",["حواف مدورة","ظل","لون","خط"],0,"تدوير.")],
 ["الصندوق: margin > border > padding > content.","border-box أريح.","rem نسبية."],"صمّم كارت تعريف بشخص.",
 ["تفهم Box Model.","تستخدم الألوان والخطوط.","تحسب الأحجام صح."])
