# -*- coding: utf-8 -*-
"""Bug Hunt challenges. Each: broken code, fixed code, expected output of the fixed code.
Build verifies: broken code FAILS (error or different output), fixed code prints expected output. Aborts otherwise."""
import json, subprocess, sys, tempfile, os
B=[]
def add(id,lang,title,broken,fixed,bug_line,question,choices,answer,hints,why):
    B.append(dict(id=id,language=lang,title=title,broken=broken,fixed=fixed,bug_line=bug_line,question=question,choices=choices,answer=answer,hints=hints,why=why))
# ---- Python
add('py1','python','نسيان النقطتين','age = 20\nif age >= 18\n    print("adult")','age = 20\nif age >= 18:\n    print("adult")',2,'إيه المشكلة في الكود؟',['نقص : في آخر سطر if','المتغير age غلط','print مكتوبة غلط','مسافات زيادة'],0,['بص على السطر التاني.','الجملة الشرطية في بايثون بتنتهي بعلامة معينة.','لازم نكتب : بعد الشرط.'],'جمل if وfor وdef لازم تنتهي بـ : في بايثون.')
add('py2','python','خطأ في اسم المتغير','name = "Sara"\nprint("Hello", nmae)','name = "Sara"\nprint("Hello", name)',2,'ليه الكود بيوقع NameError؟',['اسم المتغير مكتوب غلط (nmae)','print مش معرفة','النص ناقص علامة','لازم import'],0,['قارن الاسم في السطر 1 بالسطر 2.','فيه حرفين مبدلين.','اكتبها name.'],'الأسماء حساسة لكل حرف، والغلطة الإملائية بتعمل NameError.')
add('py3','python','جمع نص مع رقم','age = 15\nprint("I am " + age + " years old")','age = 15\nprint("I am " + str(age) + " years old")',2,'إزاي نصلحه؟',['نحوّل الرقم لنص بـ str()','نمسح print','نغير + لـ -','نحط age بين علامتين'],0,['الخطأ TypeError.','مش بنجمع نص مع رقم مباشرة.','استخدم str(age).'],'+ بين نص ورقم مش مسموحة، لازم نحوّل لنص.')
add('py4','python','فهرس برا الحدود','fruits = ["apple", "banana", "cherry"]\nprint(fruits[3])','fruits = ["apple", "banana", "cherry"]\nprint(fruits[2])',2,'إيه سبب IndexError؟',['الترقيم بيبدأ من 0 فآخر عنصر رقمه 2','القايمة فاضية','print غلط','الفاكهة اتكتبت غلط'],0,['كام عنصر في القايمة؟','الأرقام بتبدأ من صفر.','آخر عنصر فهرسه 2.'],'عدد العناصر 3 لكن الفهارس 0 و1 و2.')
add('py5','python','حلقة بتتجاهل آخر رقم','total = 0\nfor i in range(1, 5):\n    total += i\nprint(total)  # المفروض مجموع 1 لـ 5 = 15','total = 0\nfor i in range(1, 6):\n    total += i\nprint(total)  # المفروض مجموع 1 لـ 5 = 15',2,'ليه الناتج 10 مش 15؟',['range بتقف قبل الرقم الأخير، لازم 6','total غلط','for غلط','print غلط'],0,['جرب اطبع i في كل لفة.','آخر قيمة في range مش بتدخل.','استخدم range(1, 6).'],'range(a, b) بتقف عند b-1.')
add('py6','python','المسافات في الدالة','def greet(name):\nprint("Hi", name)\ngreet("Ali")','def greet(name):\n    print("Hi", name)\ngreet("Ali")',2,'إيه الغلط؟',['جسم الدالة لازم يتزاح مسافات','اسم الدالة غلط','لازم return','نسيت import'],0,['IndentationError.','السطر اللي جوه الدالة لازم يتزاح.','4 مسافات قبل print.'],'بايثون بتعتمد على المسافات لتحديد جسم الدالة.')
add('py7','python','= بدل ==','x = 5\nif x = 5:\n    print("five")','x = 5\nif x == 5:\n    print("five")',2,'إيه الصح في الشرط؟',['== للمقارنة و = للتخزين','= للمقارنة','=== للمقارنة','is للتخزين'],0,['فيه علامة = واحدة.','= بتخزن، مش بتقارن.','استخدم ==.'],'= تعيين قيمة، و== مقارنة.')
add('py8','python','نوع المدخل','a = "5"\nb = "7"\nprint(a + b)  # المفروض 12','a = "5"\nb = "7"\nprint(int(a) + int(b))  # المفروض 12',3,'ليه الناتج 57؟',['+ بين نصين بيلصقهم، لازم نحولهم int','print غلط','المتغيرات ناقصة','لازم float'],0,['الناتج 57 مش 12.','القيم بين علامات تنصيص يعني نصوص.','حوّلهم بـ int().'],'النصوص بتتلصق، علشان تجمع أرقام حوّلهم.')
# ---- JavaScript
add('js1','javascript','تغيير const','const score = 10;\nscore = 20;\nconsole.log(score);','let score = 10;\nscore = 20;\nconsole.log(score);',2,'إزاي نصلحه؟',['نستخدم let بدل const','نمسح console.log','نكتب var const','نحط ; زيادة'],0,['const مش بتتغير.','لو القيمة بتتغير استخدم let.','غيّر const لـ let.'],'const للقيم الثابتة، let لما القيمة بتتغير.')
add('js2','javascript','== بدل ===','console.log(0 == "0");\nconsole.log(0 === "0");','console.log(0 === "0");\nconsole.log(0 === 0);',1,'ليه == ممكن يبوظ منطقك؟',['بتحول الأنواع تلقائيًا فبتدي true غير متوقعة','بتكون أبطأ','مش موجودة','بتحذف المتغير'],0,['شوف ناتج أول سطر.','JS بتحوّل "0" لرقم.','استخدم === دايمًا.'],'=== بتقارن القيمة والنوع بدون تحويل.')
add('js3','javascript','نسيان return','function add(a, b) {\n  a + b;\n}\nconsole.log(add(2, 3));','function add(a, b) {\n  return a + b;\n}\nconsole.log(add(2, 3));',2,'ليه الناتج undefined؟',['الدالة مش بترجع قيمة','add غلط','console غلط','الأرقام غلط'],0,['الدالة بتحسب بس.','محتاج كلمة تطلع القيمة.','أضف return.'],'من غير return الدالة بترجع undefined.')
add('js4','javascript','حلقة لا نهائية','let i = 0;\nwhile (i < 3) {\n  console.log(i);\n}','let i = 0;\nwhile (i < 3) {\n  console.log(i);\n  i++;\n}',3,'إيه سبب التعليق؟',['i مش بتزيد فالشرط دايمًا صحيح','while غلط','console غلط','i غلط'],0,['فين بتتغير i؟','لازم الشرط يبقى false في وقت ما.','أضف i++.'],'لو متغير الشرط مش بيتغير الحلقة مش بتنتهي.')
add('js5','javascript','خاصية على undefined','const user = {};\nconsole.log(user.profile.name);','const user = {};\nconsole.log(user.profile?.name);',2,'إزاي نتجنب الخطأ؟',['نستخدم ?. قبل الخاصية','نمسح user','نضيف ;','نكتب profile.name بدون user'],0,['profile مش موجودة.','undefined.name بيعمل TypeError.','استخدم ?. (optional chaining).'],'?. بترجع undefined بدل ما توقع الخطأ.')
add('js6','javascript','جمع نص مع رقم','const a = "10";\nconst b = 5;\nconsole.log(a + b);  // المفروض 15','const a = "10";\nconst b = 5;\nconsole.log(Number(a) + b);  // المفروض 15',3,'ليه الناتج 105؟',['a نص فالـ + بتلصق','b غلط','console غلط','لازم const'],0,['الناتج 105 مش 15.','"10" نص.','حوّله بـ Number().'],'+ مع نص بتلصق، حوّل لرقم للحساب.')
# ---- HTML (verified structurally: broken has unbalanced/missing)
add('html1','html','وسم مش مقفول','<h1>عنوان\n<p>فقرة</p>','<h1>عنوان</h1>\n<p>فقرة</p>',1,'إيه الغلط؟',['h1 مش مقفول','p غلط','عنوان غلط','لازم br'],0,['كل وسم لازم يتقفل.','بص على h1.','أضف </h1>.'],'الوسوم لازم تتفتح وتتقفل بالترتيب.')
add('html2','html','صورة بدون alt','<img src="logo.png">','<img src="logo.png" alt="شعار الموقع">',1,'إيه الناقص للإتاحة؟',['خاصية alt للوصف','width','href','title'],0,['قارئ الشاشة مش هيعرف الصورة إيه.','نص بديل.','أضف alt.'],'alt بتوصف الصورة لقارئات الشاشة ولو فشل التحميل.')
def run(lang,code):
    if lang=='python':
        r=subprocess.run([sys.executable,'-c',code],capture_output=True,text=True,timeout=10)
    elif lang=='javascript':
        with tempfile.NamedTemporaryFile('w',suffix='.js',delete=False) as f: f.write(code)
        try: r=subprocess.run(['node',f.name],capture_output=True,text=True,timeout=3)
        except subprocess.TimeoutExpired: return 1,'TIMEOUT'
    else: return 0,''
    return r.returncode,(r.stdout+r.stderr).strip()
bad=0
for b in B:
    l=b['language']
    if l=='html':
        import re
        brk=b['broken'];fx=b['fixed']
        ok_b=(brk.count('<h1')!=brk.count('</h1')) or ('<img' in brk and 'alt=' not in brk)
        ok_f=(fx.count('<h1')==fx.count('</h1')) and ('<img' not in fx or 'alt=' in fx)
        if not(ok_b and ok_f): print('HTML CHECK FAIL',b['id']);bad+=1
        b['expected']='';continue
    rc1,o1=run(l,b['broken']);rc2,o2=run(l,b['fixed'])
    if rc2!=0: print('FIXED FAILS',b['id'],o2);bad+=1
    if rc1==0 and o1==o2: print('BROKEN DOES NOT FAIL',b['id'],o1);bad+=1
    b['broken_result']=o1 if rc1!=0 else o1+'  (الناتج غلط)'
    b['expected']=o2
    print(b['id'],'broken->',(o1.splitlines() or [''])[-1][:60],'| fixed->',o2[:30])
if bad: print('FAILURES',bad);sys.exit(1)
out=os.path.join(os.path.dirname(__file__),'..','..','mobile','assets','bughunt.json')
json.dump({'challenges':B},open(out,'w'),ensure_ascii=False,indent=1)
print('wrote',len(B))
