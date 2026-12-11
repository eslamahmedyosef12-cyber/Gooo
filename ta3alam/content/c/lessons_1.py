# -*- coding: utf-8 -*-
import sys,os
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from _common import mk,q
L={}
L['c_l1']=mk('أول برنامج C',
 "C هي أم اللغات: نظم التشغيل وقواعد البيانات واللغات التانية مبنية بيها. بتعلمك الكمبيوتر بيشتغل إزاي من جوه.",
 "برنامج C بيبدأ من دالة main. #include <stdio.h> بيدينا printf للطباعة. كل جملة بتنتهي بـ ;. لازم نترجم الكود (compile) قبل التشغيل. \\n سطر جديد. return 0 معناها البرنامج خلص تمام.",
 [("Compile","ترجمة الكود لبرنامج تنفيذي."),("main","نقطة بداية البرنامج."),("printf","دالة الطباعة.")],
 ["اكتب main.","اطبع بـ printf.","لاحظ ; و \\n."],
 [("Hello C","#include <stdio.h>\n\nint main(void) {\n    printf(\"Hello TA3ALAM\\n\");\n    printf(\"2 + 3 = %d\\n\", 2 + 3);\n    return 0;\n}")],
 [("نسيان ;","الترجمة هتفشل."),("نسيان \\n","كل الطباعة هتبقى على سطر واحد.")],
 "اطبع اسمك وعمرك في سطرين.",
 "#include <stdio.h>\n\nint main(void) {\n    return 0;\n}",
 "#include <stdio.h>\n\nint main(void) {\n    printf(\"Ali\\n\");\n    printf(\"%d\\n\", 20);\n    return 0;\n}",
 [q("نقطة بداية برنامج C؟",["main","start","begin","run"],0,"main."),q("%d في printf لـ؟",["رقم صحيح","نص","حرف","عشري"],0,"integer."),q("\\n معناها؟",["سطر جديد","مسافة","حذف","خطأ"],0,"newline."),q("C لازم تتعمل لها؟",["compile","interpret فقط","لا شيء","ترجمة يدوية"],0,"compile.")],
 ["main نقطة البداية.","printf للطباعة.","; في آخر الجملة."],"اكتب برنامج بيطبع جدول ضرب 2.",
 ["تكتب أول برنامج.","تفهم الترجمة.","تستخدم printf."])
L['c_l2']=mk('المتغيرات والأنواع والمدخلات',
 "في C لازم تحدد نوع المتغير: رقم صحيح، عشري، حرف.",
 "int للصحيح، double للعشري، char للحرف. printf بتستخدم %d و%f و%c. العمليات + - * / %. القسمة على int بتقطع الكسر. ملحوظة: المشغّل هنا مفيهوش إدخال من الكيبورد، فبنحط القيم في الكود.",
 [("int","عدد صحيح."),("double","عدد عشري."),("char","حرف واحد.")],
 ["اعمل متغيرات بأنواع.","اطبعهم بالصيغة المناسبة.","جرب القسمة."],
 [("أنواع وعمليات","#include <stdio.h>\n\nint main(void) {\n    int a = 7, b = 2;\n    double price = 19.5;\n    char grade = 'A';\n    printf(\"%d / %d = %d\\n\", a, b, a / b);\n    printf(\"%d / %d = %.2f\\n\", a, b, (double)a / b);\n    printf(\"باقي: %d\\n\", a % b);\n    printf(\"سعر %.1f درجة %c\\n\", price, grade);\n    return 0;\n}")],
 [("قسمة int على int","الكسر بيتقطع، حوّل لـ double."),("صيغة غلط في printf","%d لرقم و%f لعشري.")],
 "احسب متوسط 3 أرقام (بكسر) واطبعه بخانتين.",
 "#include <stdio.h>\n\nint main(void) {\n    return 0;\n}",
 "#include <stdio.h>\n\nint main(void) {\n    int a = 10, b = 15, c = 20;\n    double avg = (a + b + c) / 3.0;\n    printf(\"%.2f\\n\", avg);\n    return 0;\n}",
 [q("7 / 2 بـ int؟",["3","3.5","4","2"],0,"القسمة الصحيحة."),q("نوع الحرف؟",["char","string","int فقط","letter"],0,"char."),q("% بتديك؟",["الباقي","النسبة","القسمة","الضرب"],0,"modulo."),q("(double)a / b؟",["قسمة عشرية","خطأ","قسمة صحيحة","حذف"],0,"casting.")],
 ["الأنواع واجبة.","القسمة الصحيحة بتقطع.","casting للتحويل."],"احسب مساحة ومحيط دائرة نصف قطرها 5.",
 ["تستخدم أنواع C.","تتفادى فخ القسمة.","تنسق الطباعة."])
L['c_l3']=mk('الشروط والحلقات',
 "القرارات والتكرار هم أساس أي برنامج.",
 "if / else if / else، switch، وحلقات for وwhile وdo-while. break بتخرج من الحلقة وcontinue بتتخطى لفة. في C القيمة 0 معناها false وأي رقم تاني true.",
 [("for","حلقة بعدد معروف."),("while","حلقة بشرط."),("switch","اختيار من قيم.")],
 ["اكتب if.","اكتب for.","اكتب switch."],
 [("شروط وحلقات","#include <stdio.h>\n\nint main(void) {\n    for (int i = 1; i <= 15; i++) {\n        if (i % 15 == 0) printf(\"FizzBuzz\\n\");\n        else if (i % 3 == 0) printf(\"Fizz\\n\");\n        else if (i % 5 == 0) printf(\"Buzz\\n\");\n        else printf(\"%d\\n\", i);\n    }\n    int day = 3;\n    switch (day) {\n        case 1: printf(\"السبت\\n\"); break;\n        case 3: printf(\"الاثنين\\n\"); break;\n        default: printf(\"يوم تاني\\n\");\n    }\n    return 0;\n}")],
 [("نسيان break في switch","الكود بيكمل للحالة اللي بعدها."),("= بدل ==","= بتخزن وبتبوظ الشرط.")],
 "اطبع الأرقام الزوجية من 2 لـ 10.",
 "#include <stdio.h>\n\nint main(void) {\n    return 0;\n}",
 "#include <stdio.h>\n\nint main(void) {\n    for (int i = 2; i <= 10; i += 2) printf(\"%d\\n\", i);\n    return 0;\n}",
 [q("i++؟",["زيادة 1","نقص","ضرب","قسمة"],0,"increment."),q("false في C؟",["0","1","-","null فقط"],0,"صفر."),q("break في switch؟",["تمنع الاستمرار للحالة التالية","تكرر","تحذف","تطبع"],0,"fall-through."),q("for بتناسب؟",["عدد معروف","شرط فقط","دالة","نص"],0,"عدد لفات.")],
 ["if/else للقرار.","for للعد.","switch للقيم."],"اكتب برنامج يطبع أول 10 أرقام فيبوناتشي.",
 ["تتحكم في التدفق.","تكتب حلقات.","تستخدم switch."])
