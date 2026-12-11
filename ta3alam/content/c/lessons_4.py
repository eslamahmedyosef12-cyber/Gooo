# -*- coding: utf-8 -*-
import sys,os
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from _common import mk,q
L={}
L['c_l9']=mk(title='أحجام الأنواع وحدودها والطفح',
 intro="كل نوع في C ليه حجم بالبايت، والحجم ده بيحدد أكبر رقم يقدر يشيله. لو عديته بيحصل طفح (overflow) ونتايج غريبة. الدرس ده هيخليك تعرف حدودك قبل ما تتصدم بيها.",
 concept="sizeof بترجع حجم النوع بالبايت، و %zu هو الصيغة الصح لطباعتها. الأنواع الأساسية: char بايت واحد، int عادة 4 بايت، long 8 بايت على الأنظمة 64-بت، double 8 بايت. مكتبة limits.h فيها الحدود: INT_MAX و INT_MIN. النوع unsigned مش بيشيل سالب، فلو نقص من صفر بيرجع لأكبر قيمة، ولو زوّد على أكبر قيمة بيرجع صفر — الطفح في unsigned معرّف ومتوقع، لكنه بيسبب أخطاء منطقية خطيرة لو مش واخد بالك.",
 terms=[("sizeof","معامل بيرجع حجم النوع بالبايت."),("unsigned","نوع بدون إشارة (أرقام موجبة بس)."),("الطفح (overflow)","تجاوز أكبر قيمة ممكنة للنوع."),("limits.h","مكتبة فيها حدود الأنواع.")],
 steps=["اطبع حجم النوع بـ sizeof.","اطبع الحدود من limits.h.","جرّب تجاوز الحد وشوف النتيجة.","اختار النوع المناسب لكل حالة."],
 examples=[("أحجام الأنواع", r"""#include <stdio.h>

int main(void) {
    printf("char: %zu\n", sizeof(char));
    printf("int: %zu\n", sizeof(int));
    printf("long: %zu\n", sizeof(long));
    printf("double: %zu\n", sizeof(double));
    return 0;
}"""),
 ("حدود الأنواع", r"""#include <stdio.h>
#include <limits.h>

int main(void) {
    printf("INT_MAX = %d\n", INT_MAX);
    printf("INT_MIN = %d\n", INT_MIN);
    printf("CHAR_MAX = %d\n", CHAR_MAX);
    return 0;
}"""),
 ("الطفح في unsigned", r"""#include <stdio.h>

int main(void) {
    unsigned int u = 4294967295u;
    printf("قبل الزيادة: %u\n", u);
    u = u + 1;
    printf("بعد الزيادة: %u\n", u);
    return 0;
}""")],
 mistakes=[("استخدام %d مع حجم","لازم %zu مع sizeof وإلا الطباعة تطلع غلط."),("تخزين مبالغ كبيرة في int","استخدم long long لو الأرقام كبيرة.")],
 task="اطبع حجم كل نوع أساسي، واطبع أكبر وأصغر قيمة لـ int، واشرح في تعليق ليه الأرقام دي.",
 starter="",
 solution=r"""#include <stdio.h>
#include <limits.h>

int main(void) {
    printf("int = %zu بايت\n", sizeof(int));
    printf("من %d لحد %d\n", INT_MIN, INT_MAX);
    return 0;
}""",
 quiz=[("sizeof بترجع إيه؟",["عدد البايتات","القيمة","العنوان","النوع كله"],0,"الحجم بالبايت."),("الصيغة الصح لطباعة sizeof؟",["%d","%zu","%s","%c"],1,"%zu."),("unsigned لو زوّدت على أقصى قيمة؟",["بيرمي خطأ","بيرجع صفر","بيوقف","بيضاعف"],1,"بيلف لصفر."),("INT_MAX موجودة في؟",["stdio.h","limits.h","string.h","math.h"],1,"limits.h.")],
 summary=["sizeof بتقيس حجم النوع بالبايت.","limits.h فيها الحدود.","الطفح بيلف القيمة وبيسبب أخطاء منطقية."],
 homework="اكتب برنامج بيطبع جدول: النوع، حجمه، أكبر قيمة، أصغر قيمة، واشرح كل سطر بتعليق.",
 objectives=["تعرف حجم كل نوع.","تطبع حدود الأنواع.","تفهم الطفح وتحذر منه."])
L['c_l10']=mk(title='العمليات الحسابية والقسمة الصحيحة',
 intro="في C القسمة بين عددين صحيحين بتطلع عدد صحيح، والكسر بيضيع. ده مش خطأ في اللغة، ده تصميم لازم تفهمه وإلا حساباتك هتطلع غلط.",
 concept="العامل / بين int و int بيعمل قسمة صحيحة (17/5 = 3)، و % بيرجع الباقي (17%5 = 2). لو عايز كسر لازم واحد من الطرفين يكون double. الأولوية زي الرياضيات: * و / قبل + و -. x++ بترجع القيمة القديمة بعدين تزوّد، و ++x بتزوّد الأول بعدين ترجع. ماتحطش x++ و x في نفس printf لأن ترتيب التقييم غير محدد.",
 terms=[("قسمة صحيحة","قسمة بترمي الكسر."),("modulo (%)","باقي القسمة."),("casting","تحويل النوع."),("x++ / ++x","زيادة بعدية / قبلية.")],
 steps=["جرب القسمة على أعداد صحيحة.","استخدم % للباقي.","حوّل لـ double لو محتاج كسر.","اتأكد من الأولوية بالأقواس."],
 examples=[("القسمة والباقي", r"""#include <stdio.h>

int main(void) {
    int a = 17, b = 5;
    printf("%d / %d = %d\n", a, b, a / b);
    printf("%d %% %d = %d\n", a, b, a % b);
    printf("بالكسور: %.2f\n", (double)a / b);
    return 0;
}"""),
 ("الزيادة والأولوية", r"""#include <stdio.h>

int main(void) {
    int x = 5;
    printf("x قبل: %d\n", x);
    printf("x++ بترجع: %d\n", x++);
    printf("x بعد: %d\n", x);
    int y = 5;
    printf("++y بترجع: %d\n", ++y);
    printf("2 + 3 * 4 = %d\n", 2 + 3 * 4);
    printf("(2 + 3) * 4 = %d\n", (2 + 3) * 4);
    return 0;
}"""),
 ("تقسيم فاتورة", r"""#include <stdio.h>

int main(void) {
    int total = 100;
    int parts = 3;
    int each = total / parts;
    int rest = total % parts;
    printf("كل واحد: %d والباقي: %d\n", each, rest);
    return 0;
}""")],
 mistakes=[("توقع كسر من قسمة صحيحة","17/5 = 3 مش 3.4، حوّل لـ double."),("كتابة x++ و x في نفس الاستدعاء","ترتيب التقييم غير محدد، افصلهم في سطور.")],
 task="اكتب برنامج بيقسم 250 جنيه على 7 أشخاص ويطبع نصيب كل واحد والباقي، واطبع النصيب بالكسور كمان.",
 starter="",
 solution=r"""#include <stdio.h>

int main(void) {
    int total = 250, people = 7;
    printf("نصيب كل واحد: %d\n", total / people);
    printf("الباقي: %d\n", total % people);
    printf("بالكسور: %.2f\n", (double)total / people);
    return 0;
}""",
 quiz=[("17/5 في C بترجع؟",["3.4","3","4","2"],1,"قسمة صحيحة."),("17%5 بترجع؟",["3","2","0","1"],1,"الباقي 2."),("إزاي تطلع كسر؟",["استخدم %","حوّل لـ double","استخدم int","مستحيل"],1,"casting لـ double."),("x++ بترجع؟",["القيمة بعد الزيادة","القيمة قبل الزيادة","صفر","خطأ"],1,"القيمة القديمة.")],
 summary=["/ بين صحيحين قسمة صحيحة.","% للباقي.","double للكسور والأقواس للأولوية."],
 homework="اكتب حاسبة تطبع لكل عملية: الناتج الصحيح، الناتج بالكسور، والباقي، مع شرح كل سطر.",
 objectives=["تفرّق بين القسمة الصحيحة والعشرية.","تستخدم % صح.","تفهم الأولوية والزيادة."])
L['c_l11']=mk(title='switch و enum',
 intro="لما يكون عندك اختيار من قيم محدودة، switch أوضح وأسرع من سلسلة if. و enum بيخلي الأرقام السحرية أسماء مفهومة.",
 concept="switch بتقارن قيمة واحدة بمجموعة case. break بتخرج من الـ switch، ولو نسيته الكود بيكمل ينفذ الحالات اللي بعدها (fallthrough) — وده ساعات مطلوب وساعات كارثة. default بيتنفذ لو مفيش حالة مطابقة. enum بتعرّف مجموعة أسماء ثابتة (PENDING, ACTIVE, DONE) وقيمها أرقام بالترتيب من صفر، فبتستخدمها بدل 0 و1 و2.",
 terms=[("switch","اختيار متعدد على قيمة واحدة."),("case / break","حالة / خروج من الـ switch."),("fallthrough","كملان التنفيذ للحالة التالية."),("enum","مجموعة أسماء ثابتة بقيم رقمية.")],
 steps=["حدد القيمة اللي هتتفحص.","اكتب الحالات مع break.","ضيف default.","استخدم enum لأسماء الحالات."],
 examples=[("switch على الدرجات", r"""#include <stdio.h>

int main(void) {
    int grade = 85;
    switch (grade / 10) {
        case 10:
        case 9:
            printf("A\n");
            break;
        case 8:
            printf("B\n");
            break;
        default:
            printf("محتاج تحسين\n");
    }
    return 0;
}"""),
 ("enum للحالات", r"""#include <stdio.h>

enum Status { PENDING, ACTIVE, DONE };

int main(void) {
    enum Status s = ACTIVE;
    if (s == ACTIVE) printf("الحالة: نشط\n");
    printf("قيمة DONE = %d\n", DONE);
    return 0;
}"""),
 ("نسيان break", r"""#include <stdio.h>

int main(void) {
    int day = 2;
    switch (day) {
        case 1:
            printf("سبت\n");
        case 2:
            printf("حد\n");
        case 3:
            printf("اتنين\n");
            break;
        default:
            printf("يوم تاني\n");
    }
    return 0;
}""")],
 mistakes=[("نسيان break","الكود هينفذ حالات مش بتاعته."),("استخدام أرقام صريحة بدل enum","الكود يبقى غامض وصعب التعديل.")],
 task="اكتب برنامج فيه enum لثلاث حالات طلب (جديد، قيد التنفيذ، مكتمل)، واطبع رسالة لكل حالة بـ switch.",
 starter="",
 solution=r"""#include <stdio.h>

enum Order { NEW, DOING, DONE };

int main(void) {
    enum Order o = DOING;
    switch (o) {
        case NEW: printf("طلب جديد\n"); break;
        case DOING: printf("قيد التنفيذ\n"); break;
        case DONE: printf("تم التسليم\n"); break;
    }
    return 0;
}""",
 quiz=[("break بتعمل إيه في switch؟",["تكمل للحالة التالية","تخرج من الـ switch","تحذف الحالة","تطبع"],1,"بتخرج."),("قيمة أول عنصر في enum؟",["1","0","-1","عشوائي"],1,"صفر."),("default بيتنفذ امتى؟",["دايمًا","لو مفيش حالة مطابقة","قبل الكل","بعد break"],1,"عند عدم المطابقة."),("نسيان break بيعمل إيه؟",["خطأ ترجمة","fallthrough","بيوقف البرنامج","مفيش تأثير"],1,"كملان التنفيذ.")],
 summary=["switch للاختيار المتعدد.","break ضرورية.","enum بيسمي القيم."],
 homework="اكتب برنامج آلة حالة بسيطة للطلب: جديد -> قيد التنفيذ -> مكتمل، واطبع الانتقالات المسموحة لكل حالة.",
 objectives=["تستخدم switch صح.","تعرف فخ fallthrough.","تستخدم enum لأسماء الحالات."])
L['c_l12']=mk(title='النصوص في C: string.h والأمان',
 intro="C مفيش فيها نوع نص جاهز: النص مصفوفة حروف بتنتهي بحرف صفر. الفهم ده هو اللي يمنع أشهر أخطاء الأمان في تاريخ البرمجة.",
 concept="النص في C مصفوفة char بتنتهي بالحرف '\\0' (nul). strlen بترجع الطول بدون الحرف الأخير، strcmp بتقارن وبترجع صفر لو متساويين، strcpy بتنسخ و strcat بتدمج. أخطر حاجة: الدوال دي مش بتعرف حجم المصفوفة، فلو النص أطول من المساحة بيكتب بره المصفوفة (buffer overflow). الحل: strncat و snprintf اللي بياخدوا حجم، أو تتأكد من الحجم بنفسك.",
 terms=[("nul terminator","حرف صفر بينهي النص."),("strlen","طول النص."),("strcmp","مقارنة نصين."),("buffer overflow","كتابة بره مساحة المصفوفة."),("strncat","دمج بحجم محدود.")],
 steps=["عرّف مصفوفة بحجم كافي.","استخدم strlen و strcmp.","انسخ بـ strcpy بحذر.","استخدم النسخ المحدود بالحجم."],
 examples=[("الطول والمقارنة", r"""#include <stdio.h>
#include <string.h>

int main(void) {
    char name[20] = "Yosef";
    printf("الطول: %zu\n", strlen(name));
    printf("نفس النص؟ %s\n", strcmp(name, "Yosef") == 0 ? "أيوة" : "لأ");
    printf("أكبر من Ali؟ %s\n", strcmp(name, "Ali") > 0 ? "أيوة" : "لأ");
    return 0;
}"""),
 ("النسخ والدمج", r"""#include <stdio.h>
#include <string.h>

int main(void) {
    char first[20] = "TA3";
    char second[20] = "ALAM";
    strcat(first, second);
    printf("%s\n", first);
    char copy[20];
    strcpy(copy, first);
    printf("%s طوله %zu\n", copy, strlen(copy));
    return 0;
}"""),
 ("الدمج الآمن بالحجم", r"""#include <stdio.h>
#include <string.h>

int main(void) {
    char small[6] = "abc";
    printf("المساحة: %zu والطول: %zu\n", sizeof(small), strlen(small));
    strncat(small, "de", sizeof(small) - strlen(small) - 1);
    printf("بعد الدمج الآمن: %s\n", small);
    return 0;
}""")],
 mistakes=[("نسيان الحرف النهائي","مصفوفة بدون \\0 بتطبع زبالة."),("نسخ نص أطول من المصفوفة","buffer overflow. استخدم الحجم دايماً.")],
 task="اكتب برنامج بيجمع اسمين في نص واحد، ويطبع الطول الكلي، وبيتأكد إن النص مش أطول من المساحة.",
 starter="",
 solution=r"""#include <stdio.h>
#include <string.h>

int main(void) {
    char full[30] = "Yosef";
    char last[10] = " Eslam";
    if (strlen(full) + strlen(last) < sizeof(full)) {
        strcat(full, last);
        printf("%s (%zu)\n", full, strlen(full));
    } else {
        printf("المساحة مش كفاية\n");
    }
    return 0;
}""",
 quiz=[("النص في C بينتهي بـ؟",["مسافة","حرف صفر","سطر جديد","فاصلة"],1,"nul."),("strcmp بترجع صفر امتى؟",["لو النصين متساويين","لو مختلفين","دايمًا","لو فاضيين بس"],0,"عند التساوي."),("strlen بتحسب الحرف النهائي؟",["أيوة","لأ","مرات","حسب النوع"],1,"لأ."),("أخطر مشكلة في strcpy؟",["بطيئة","buffer overflow","مش موجودة","بتحول النوع"],1,"تجاوز المساحة.")],
 summary=["النص مصفوفة char + nul.","strlen/strcmp/strcpy/strcat أهم الدوال.","الحجم المحدود يحمي من التجاوز."],
 homework="اكتب برنامج بيقرأ اسمين في مصفوفتين، ويتحقق من الطول، ويطبع الاسم الكامل أو رسالة إن المساحة مش كفاية.",
 objectives=["تفهم تمثيل النص في C.","تستخدم دوال string.h.","تتجنب تجاوز المساحة."])
L['c_l13']=mk(title='المصفوفات المتعددة والعلاقة بالمؤشرات',
 intro="المصفوفة في C مش صندوق سحري: هي عنوان أول عنصر. لما تفهم ده، الحلقات والمؤشرات والمصفوفات المتعددة كلها تبقى فكرة واحدة.",
 concept="مصفوفة ثنائية [صفوف][أعمدة] بتتحفظ في الذاكرة صف ورا صف، فبتوصل للعنصر بحلقتين. اسم المصفوفة بيتحول تلقائيًا لمؤشر لأول عنصر، فـ nums[i] معناها *(nums + i) بالظبط. sizeof(nums) بترجع حجم المصفوفة كلها بالبايت، فلو قسمت على sizeof(nums[0]) تطلع عدد العناصر. الفكرة دي أساس كل حلقات الطباعة والبحث.",
 terms=[("مصفوفة 2D","مصفوفة صفوف وأعمدة."),("مؤشر","متغير بيشيل عنوان."),("*(p + i)","قيمة العنصر رقم i."),("sizeof","حجم بالبايت.")],
 steps=["عرّف المصفوفة بحجم واضح.","استخدم حلقتين للصفوف والأعمدة.","اطبع بعنوان أو بمؤشر.","احسب عدد العناصر بـ sizeof."],
 examples=[("طباعة مصفوفة 2D", r"""#include <stdio.h>

int main(void) {
    int grid[2][3] = {{1, 2, 3}, {4, 5, 6}};
    for (int i = 0; i < 2; i++) {
        for (int j = 0; j < 3; j++) {
            printf("%d ", grid[i][j]);
        }
        printf("\n");
    }
    return 0;
}"""),
 ("مجموع كل صف", r"""#include <stdio.h>

int main(void) {
    int grid[2][3] = {{1, 2, 3}, {4, 5, 6}};
    for (int i = 0; i < 2; i++) {
        int sum = 0;
        for (int j = 0; j < 3; j++) sum += grid[i][j];
        printf("مجموع الصف %d = %d\n", i, sum);
    }
    return 0;
}"""),
 ("المصفوفة والمؤشر", r"""#include <stdio.h>

int main(void) {
    int nums[4] = {10, 20, 30, 40};
    int *p = nums;
    printf("nums[0] = %d و *p = %d\n", nums[0], *p);
    printf("nums[2] = %d و *(p + 2) = %d\n", nums[2], *(p + 2));
    printf("عدد العناصر: %zu\n", sizeof(nums) / sizeof(nums[0]));
    return 0;
}""")],
 mistakes=[("الخلط بين عدد الصفوف والأعمدة","الترتيب [صفوف][أعمدة]، الغلط بيطلع نتايج عجيبة."),("استخدام sizeof على مؤشر","بيرجع حجم المؤشر مش المصفوفة.")],
 task="اعمل مصفوفة 3×3، اطبعها، واطبع مجموع كل عمود.",
 starter="",
 solution=r"""#include <stdio.h>

int main(void) {
    int m[3][3] = {{1, 2, 3}, {4, 5, 6}, {7, 8, 9}};
    for (int j = 0; j < 3; j++) {
        int sum = 0;
        for (int i = 0; i < 3; i++) sum += m[i][j];
        printf("مجموع العمود %d = %d\n", j, sum);
    }
    return 0;
}""",
 quiz=[("nums[i] تكافئ؟",["*(nums + i)","nums + i","&nums[i]","nums * i"],0,"نفس المعنى."),("sizeof(nums) بترجع؟",["عدد العناصر","حجم المصفوفة بالبايت","أول عنصر","العنوان"],1,"الحجم بالبايت."),("مصفوفة 2D بتتحفظ إزاي؟",["صفوف ورا بعض","عشوائي","مقلوبة","في المكدس بس"],0,"صف ورا صف."),("عدد العناصر =؟",["sizeof(nums)","sizeof(nums[0])","sizeof(nums)/sizeof(nums[0])","strlen"],2,"قسمة الحجمين.")],
 summary=["2D = صفوف وأعمدة وحلقتين.","اسم المصفوفة مؤشر لأول عنصر.","sizeof يحسب عدد العناصر."],
 homework="اعمل مصفوفة درجات 4 طلاب × 3 مواد، اطبع أعلى درجة لكل مادة ومتوسط كل طالب.",
 objectives=["تستخدم المصفوفات المتعددة.","تربط المصفوفة بالمؤشر.","تحسب عدد العناصر صح."])
L['c_l14']=mk(title='المؤشرات المتقدمة: المرجع و NULL',
 intro="أهم فايدة للمؤشر: تخلي الدالة تعدّل متغير بره عنها. و NULL بيحميك من القراءة من عنوان مش موجود.",
 concept="& بترجع عنوان المتغير، و * بتقرأ أو تعدّل القيمة اللي في العنوان. لما تبعتها لدالة، الدالة تقدر تغيّر الأصل — ده اسمه تمرير بالمرجع (pass by reference). مؤشر لمؤشر (**) بيستخدم لما الدالة محتاجة تغيّر المؤشر نفسه. NULL معناها مؤشر مش بيشاور على حاجة، وأي قراءة منه بتوقف البرنامج، فدايمًا تحقق قبل الاستخدام.",
 terms=[("&","عنوان المتغير."),("*","قيمة العنوان."),("pass by reference","تمرير عنوان عشان التعديل."),("**","مؤشر لمؤشر."),("NULL","مؤشر فاضي.")],
 steps=["خد عنوان المتغير بـ &.","مرره للدالة.","عدّل جوه الدالة بـ *.","تحقق من NULL قبل أي قراءة."],
 examples=[("تعديل من دالة", r"""#include <stdio.h>

void increment(int *value) {
    *value = *value + 1;
}

int main(void) {
    int x = 10;
    increment(&x);
    printf("بعد الزيادة: %d\n", x);
    return 0;
}"""),
 ("مؤشر لمؤشر", r"""#include <stdio.h>

int main(void) {
    int x = 7;
    int *p = &x;
    int **pp = &p;
    printf("x = %d\n", x);
    printf("*p = %d\n", *p);
    printf("**pp = %d\n", **pp);
    **pp = 9;
    printf("x بعد التعديل = %d\n", x);
    return 0;
}"""),
 ("التحقق من NULL", r"""#include <stdio.h>

int main(void) {
    int *p = NULL;
    if (p == NULL) {
        printf("المؤشر فاضي، ممنوع نقرأ منه\n");
    }
    int value = 5;
    p = &value;
    if (p != NULL) printf("القيمة: %d\n", *p);
    return 0;
}""")],
 mistakes=[("قراءة من مؤشر NULL","البرنامج بيقع (segmentation fault)."),("نسيان & عند تمرير المتغير","الدالة بتاخد عنوان غلط.")],
 task="اكتب دالة swap بتبدّل قيمتين، واختبرها واطبع القيم قبل وبعد.",
 starter="",
 solution=r"""#include <stdio.h>

void swap(int *a, int *b) {
    int temp = *a;
    *a = *b;
    *b = temp;
}

int main(void) {
    int x = 3, y = 8;
    printf("قبل: %d %d\n", x, y);
    swap(&x, &y);
    printf("بعد: %d %d\n", x, y);
    return 0;
}""",
 quiz=[("& بترجع إيه؟",["القيمة","العنوان","الحجم","النوع"],1,"العنوان."),("pass by reference معناه؟",["نسخة من القيمة","تمرير عنوان للتعديل","تمرير نص","تمرير مصفوفة بس"],1,"عنوان."),("القراءة من NULL؟",["بترجع صفر","بتوقف البرنامج","عادية","بترجع NULL"],1,"خطأ تشغيل."),("**pp بتقرأ؟",["قيمة المؤشر","قيمة المتغير النهائي","العنوان","الحجم"],1,"القيمة النهائية.")],
 summary=["& للعنوان و * للقيمة.","المؤشرات بتسمح بتعديل الأصل.","NULL لازم تتحقق منه."],
 homework="اكتب دالة بتستقبل مؤشر لمصفوفة وطولها وتحسب المتوسط، وتتحقق من NULL قبل الشغل.",
 objectives=["تعدّل قيم من داخل الدوال.","تفهم المؤشر لمؤشر.","تحمي الكود من NULL."])
L['c_l15']=mk(title='الذاكرة الديناميكية: malloc و free',
 intro="لما الحجم مش معروف وقت الكتابة (عدد طلبة، نص من المستخدم)، بتطلب ذاكرة وقت التشغيل. القوة دي معاها مسؤولية: لازم ترجّع الذاكرة بعد ما تخلص.",
 concept="malloc بتحجز عدد بايتات وبترجع مؤشر لأولها، أو NULL لو فشلت. calloc بتحجز وتصفّر. realloc بتغيّر حجم الحجز وتحافظ على البيانات. free بترجّع الذاكرة للنظام. لو نسيت free بيحصل تسريب (memory leak)، ولو استخدمت مؤشر بعد free بيحصل سلوك غير معرّف. عادة آمنة: تحقق من NULL، استخدم، free، وبعدها خلي المؤشر NULL.",
 terms=[("malloc","حجز ذاكرة."),("calloc","حجز وتصفير."),("realloc","تغيير الحجم."),("free","تحرير الذاكرة."),("memory leak","ذاكرة محجوزة ومش متحررة.")],
 steps=["احسب الحجم = العدد × sizeof.","احجز وتأكد إن المؤشر مش NULL.","استخدم الذاكرة.","free وخلي المؤشر NULL."],
 examples=[("حجز وملء وتحرير", r"""#include <stdio.h>
#include <stdlib.h>

int main(void) {
    int n = 4;
    int *arr = malloc(n * sizeof(int));
    if (arr == NULL) {
        printf("فشل التخصيص\n");
        return 1;
    }
    for (int i = 0; i < n; i++) arr[i] = (i + 1) * 10;
    for (int i = 0; i < n; i++) printf("%d ", arr[i]);
    printf("\n");
    free(arr);
    arr = NULL;
    return 0;
}"""),
 ("calloc و realloc", r"""#include <stdio.h>
#include <stdlib.h>

int main(void) {
    int n = 3;
    int *arr = calloc(n, sizeof(int));
    for (int i = 0; i < n; i++) printf("%d ", arr[i]);
    printf("\n");
    int *bigger = realloc(arr, 5 * sizeof(int));
    if (bigger != NULL) {
        arr = bigger;
        arr[3] = 99;
        printf("بعد التوسيع: %d\n", arr[3]);
    }
    free(arr);
    return 0;
}"""),
 ("التحرير وتصفير المؤشر", r"""#include <stdio.h>
#include <stdlib.h>

int main(void) {
    int *p = malloc(sizeof(int));
    if (p == NULL) return 1;
    *p = 42;
    printf("القيمة: %d\n", *p);
    free(p);
    p = NULL;
    printf("بعد التحرير المؤشر بقى NULL\n");
    return 0;
}""")],
 mistakes=[("نسيان free","تسريب ذاكرة بيكبر مع كل تشغيل."),("استخدام المؤشر بعد free","سلوك غير معرّف. صفّره بعد التحرير.")],
 task="احجز مصفوفة بحجم يدخله المستخدم (ثابت في الكود)، املأها بمربعات الأرقام، اطبعها، ثم حررها.",
 starter="",
 solution=r"""#include <stdio.h>
#include <stdlib.h>

int main(void) {
    int n = 5;
    int *arr = malloc(n * sizeof(int));
    if (arr == NULL) return 1;
    for (int i = 0; i < n; i++) arr[i] = (i + 1) * (i + 1);
    for (int i = 0; i < n; i++) printf("%d ", arr[i]);
    printf("\n");
    free(arr);
    arr = NULL;
    return 0;
}""",
 quiz=[("malloc بترجع إيه لو فشلت؟",["صفر","NULL","-1","عنوان عشوائي"],1,"NULL."),("calloc بتزيد إيه؟",["السرعة","التصفير","الحجم","الحماية"],1,"بتصفّر."),("realloc بتعمل إيه؟",["تحرر","تغيّر الحجم","تصفّر","تنسخ النص"],1,"تغيير الحجم."),("نسيان free بيعمل؟",["تسريب ذاكرة","خطأ ترجمة","بطء بس","مفيش مشكلة"],0,"memory leak.")],
 summary=["malloc/calloc/realloc للحجز و free للتحرير.","تحقق من NULL دايمًا.","صفّر المؤشر بعد free."],
 homework="اكتب برنامج بيحجز مصفوفة، يوسّعها بـ realloc مرتين، ويطبع الحجم في كل مرة، ويحررها في الآخر.",
 objectives=["تحجز ذاكرة وقت التشغيل.","تتعامل مع NULL.","تحرر الذاكرة بأمان."])
L['c_l16']=mk(title='المشروع: تقرير نتائج وترتيب بـ qsort',
 intro="المشروع ده بيجمع كل حاجة اتعلمتها: struct، مصفوفات، مؤشرات، دوال، وترتيب. هتبني تقرير نتائج طلبة مرتب من الأعلى للأقل.",
 concept="qsort دالة مكتبة بترتب أي مصفوفة، وبتاخد دالة مقارنة انت بتكتبها. دالة المقارنة بتاخد مؤشرين void*، وبتحولهم للنوع الصح، وبترجع رقم سالب لو الأول أصغر، وموجب لو أكبر، وصفر لو متساويين. مع struct، المقارنة بتوصل للحقل اللي عايز ترتب بيه بـ ->. الفكرة الهندسية: الترتيب نفسه جاهز، انت بس بتقول القاعدة.",
 terms=[("qsort","دالة ترتيب عامة في stdlib."),("دالة مقارنة","دالة بتحدد ترتيب عنصرين."),("void*","مؤشر لنوع غير محدد."),("typedef","اسم مختصر لنوع."),("->","الوصول لحقل من خلال مؤشر.")],
 steps=["عرّف struct بـ typedef.","املأ مصفوفة الطلبة.","اكتب دالة المقارنة.","رتّب بـ qsort واطبع التقرير."],
 examples=[("ترتيب أرقام بـ qsort", r"""#include <stdio.h>
#include <stdlib.h>

int cmp(const void *a, const void *b) {
    int x = *(const int *)a;
    int y = *(const int *)b;
    return x - y;
}

int main(void) {
    int nums[] = {5, 2, 9, 1};
    int n = sizeof(nums) / sizeof(nums[0]);
    qsort(nums, n, sizeof(int), cmp);
    for (int i = 0; i < n; i++) printf("%d ", nums[i]);
    printf("\n");
    return 0;
}"""),
 ("ترتيب طلبة بالدرجة", r"""#include <stdio.h>
#include <stdlib.h>

typedef struct { char name[20]; int grade; } Student;

int byGrade(const void *a, const void *b) {
    const Student *x = (const Student *)a;
    const Student *y = (const Student *)b;
    return y->grade - x->grade;
}

int main(void) {
    Student s[3] = {{"Ali", 70}, {"Sara", 95}, {"Omar", 85}};
    qsort(s, 3, sizeof(Student), byGrade);
    for (int i = 0; i < 3; i++) printf("%s: %d\n", s[i].name, s[i].grade);
    return 0;
}"""),
 ("تقرير بإحصاءات", r"""#include <stdio.h>

typedef struct { char name[20]; int grade; } Student;

int main(void) {
    Student s[3] = {{"Ali", 70}, {"Sara", 95}, {"Omar", 85}};
    int sum = 0, best = 0;
    for (int i = 0; i < 3; i++) {
        sum += s[i].grade;
        if (s[i].grade > best) best = s[i].grade;
    }
    printf("المتوسط: %.1f\n", (double)sum / 3);
    printf("الأعلى: %d\n", best);
    return 0;
}""")],
 mistakes=[("الترتيب بـ y - x بدل x - y من غير ما تنتبه","بيطلع ترتيب مقلوب. حدد انت عايز تصاعدي ولا تنازلي."),("نسيان تحويل void* للنوع الصح","قراءة غلط في الذاكرة. لازم (const Student *).")],
 task="اعمل مصفوفة 4 طلبة (اسم ودرجة)، رتبها تنازلي بـ qsort، واطبع الترتيب مع رقم المركز.",
 starter="",
 solution=r"""#include <stdio.h>
#include <stdlib.h>

typedef struct { char name[20]; int grade; } Student;

int byGrade(const void *a, const void *b) {
    const Student *x = (const Student *)a;
    const Student *y = (const Student *)b;
    return y->grade - x->grade;
}

int main(void) {
    Student s[4] = {{"Ali", 70}, {"Sara", 95}, {"Omar", 85}, {"Nada", 60}};
    qsort(s, 4, sizeof(Student), byGrade);
    for (int i = 0; i < 4; i++) printf("%d) %s - %d\n", i + 1, s[i].name, s[i].grade);
    return 0;
}""",
 quiz=[("qsort بتاخد إيه؟",["المصفوفة والحجم ودالة مقارنة","نص","رقم","ملف"],0,"بيانات + مقارنة."),("دالة المقارنة بترجع صفر امتى؟",["لو الأول أكبر","لو متساويين","دايماً","لو فاضيين"],1,"عند التساوي."),("void* معناها؟",["مؤشر لنوع غير محدد","نص","رقم صحيح","مصفوفة"],0,"مؤشر عام."),("-> بتستخدم في؟",["الوصول لحقل من مؤشر","القسمة","الطباعة","المقارنة"],0,"حقل من مؤشر.")],
 summary=["qsort بترتب أي نوع بدالة مقارنة.","المقارنة بترجع سالب/صفر/موجب.","struct + qsort = تقارير جاهزة."],
 homework="طوّر التقرير: أضف مادة تانية لكل طالب، واطبع ترتيب كل مادة لوحدها، والترتيب بالمعدل الكلي، مع عدد الناجحين.",
 objectives=["تستخدم qsort بدالة مقارنة.","ترتب struct بمؤشرات.","تبني تقرير نتائج كامل."])
