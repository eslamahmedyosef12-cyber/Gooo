# -*- coding: utf-8 -*-
import sys,os
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from _common import mk,q
PROJ=r'''#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* نظام إدارة مخزون: مصفوفة ديناميكية + بحث + ترتيب + تقارير + معالجة أخطاء */
typedef struct {
    int id;
    char name[24];
    int qty;
    int priceCents;   /* بالقروش علشان نتجنب أخطاء الأعداد العشرية */
} Item;

typedef struct {
    Item *items;
    int count;
    int capacity;
} Inventory;

typedef enum { OK = 0, ERR_DUP, ERR_NOT_FOUND, ERR_STOCK, ERR_INVALID, ERR_MEM } Status;

static const char *statusText(Status s) {
    switch (s) {
        case OK: return "تم";
        case ERR_DUP: return "رقم مكرر";
        case ERR_NOT_FOUND: return "غير موجود";
        case ERR_STOCK: return "المخزون لا يكفي";
        case ERR_INVALID: return "بيانات غير صالحة";
        default: return "نفاد الذاكرة";
    }
}

static void invInit(Inventory *inv) {
    inv->items = NULL;
    inv->count = 0;
    inv->capacity = 0;
}

static void invFree(Inventory *inv) {
    free(inv->items);
    invInit(inv);
}

static int findIndex(const Inventory *inv, int id) {
    for (int i = 0; i < inv->count; i++)
        if (inv->items[i].id == id) return i;
    return -1;
}

static Status invAdd(Inventory *inv, int id, const char *name, int qty, int priceCents) {
    if (id <= 0 || qty < 0 || priceCents <= 0 || strlen(name) == 0 || strlen(name) >= sizeof(inv->items[0].name))
        return ERR_INVALID;
    if (findIndex(inv, id) >= 0) return ERR_DUP;
    if (inv->count == inv->capacity) {
        int newCap = inv->capacity == 0 ? 2 : inv->capacity * 2;
        Item *bigger = realloc(inv->items, newCap * sizeof(Item));
        if (bigger == NULL) return ERR_MEM;
        inv->items = bigger;
        inv->capacity = newCap;
    }
    Item *it = &inv->items[inv->count++];
    it->id = id;
    strcpy(it->name, name);
    it->qty = qty;
    it->priceCents = priceCents;
    return OK;
}

static Status invSell(Inventory *inv, int id, int qty, int *totalCents) {
    int i = findIndex(inv, id);
    if (i < 0) return ERR_NOT_FOUND;
    if (qty <= 0) return ERR_INVALID;
    if (inv->items[i].qty < qty) return ERR_STOCK;
    inv->items[i].qty -= qty;
    *totalCents = qty * inv->items[i].priceCents;
    return OK;
}

static Status invRemove(Inventory *inv, int id) {
    int i = findIndex(inv, id);
    if (i < 0) return ERR_NOT_FOUND;
    for (int j = i; j < inv->count - 1; j++) inv->items[j] = inv->items[j + 1];
    inv->count--;
    return OK;
}

static int byValueDesc(const void *a, const void *b) {
    const Item *x = a, *y = b;
    long vx = (long)x->qty * x->priceCents, vy = (long)y->qty * y->priceCents;
    return (vx < vy) - (vx > vy);
}

static void report(Inventory *inv) {
    qsort(inv->items, inv->count, sizeof(Item), byValueDesc);
    long total = 0;
    printf("%-4s %-14s %5s %9s\n", "ID", "الاسم", "الكمية", "القيمة");
    for (int i = 0; i < inv->count; i++) {
        long v = (long)inv->items[i].qty * inv->items[i].priceCents;
        total += v;
        printf("%-4d %-14s %5d %6ld.%02ld\n", inv->items[i].id, inv->items[i].name, inv->items[i].qty, v / 100, v % 100);
    }
    printf("إجمالي قيمة المخزون: %ld.%02ld\n", total / 100, total % 100);
}

int main(void) {
    Inventory inv;
    invInit(&inv);
    printf("%s\n", statusText(invAdd(&inv, 1, "Keyboard", 10, 25000)));
    printf("%s\n", statusText(invAdd(&inv, 2, "Mouse", 25, 9000)));
    printf("%s\n", statusText(invAdd(&inv, 3, "Monitor", 4, 180000)));
    printf("%s\n", statusText(invAdd(&inv, 2, "Dup", 1, 100)));
    printf("%s\n", statusText(invAdd(&inv, 4, "", 1, 100)));
    int total = 0;
    Status s = invSell(&inv, 2, 5, &total);
    printf("بيع: %s (%d.%02d)\n", statusText(s), total / 100, total % 100);
    printf("بيع: %s\n", statusText(invSell(&inv, 3, 9, &total)));
    printf("بيع: %s\n", statusText(invSell(&inv, 99, 1, &total)));
    printf("حذف: %s\n", statusText(invRemove(&inv, 1)));
    report(&inv);
    int ok = inv.count == 2 && inv.items[0].id == 3;
    printf("%s\n", ok ? "كل الاختبارات نجحت" : "فشل اختبار");
    invFree(&inv);
    return ok ? 0 : 1;
}'''
L={}
L['c_l8']=mk('المشروع النهائي: نظام إدارة مخزون احترافي بلغة C',
 "المشروع النهائي في C: نظام مخزون كامل بمستوى محترف: مصفوفة ديناميكية بتكبر لوحدها (realloc)، بحث، بيع بتحقق من المخزون، حذف، ترتيب بـ qsort، تقرير مالي بدقة (بالقروش بدل الأعداد العشرية)، ومعالجة أخطاء بـ enum بدل الأرقام السحرية.",
 "التصميم: struct للعنصر وstruct للمخزن فيها المؤشر والعدد والسعة، دوال صغيرة كل واحدة بتعمل حاجة واحدة وترجع Status. الذاكرة بتتحجز في invAdd وبتتحرر في invFree. القيم المالية integers (قروش). الأخطاء متوقعة وبتتعالج مش بتوقع البرنامج.",
 [("realloc","تكبير ذاكرة محجوزة."),("Status enum","رموز واضحة للأخطاء."),("Encapsulation","تجميع البيانات مع الدوال اللي بتشتغل عليها.")],
 ["اقرأ الـ structs الأول.","تتبع invAdd وإزاي المصفوفة بتكبر.","ضيف دالة invRestock.","جرب حالات الخطأ."],
 [("نظام المخزون",PROJ)],
 [("حفظ المبالغ كأعداد عشرية","استخدم أعداد صحيحة بالقروش."),("نسيان free","كل malloc/realloc لازم يقابلها تحرير.")],
 "ضيف دالة invRestock(inv, id, qty) تزود الكمية، وجرّبها على الماوس.",
 PROJ,
 PROJ.replace("static Status invRemove","static Status invRestock(Inventory *inv, int id, int qty) {\n    int i = findIndex(inv, id);\n    if (i < 0) return ERR_NOT_FOUND;\n    if (qty <= 0) return ERR_INVALID;\n    inv->items[i].qty += qty;\n    return OK;\n}\n\nstatic Status invRemove",1).replace("    report(&inv);","    printf(\"توريد: %s\\n\", statusText(invRestock(&inv, 2, 10)));\n    report(&inv);",1),
 [q("ليه نخزن السعر بالقروش؟",["لتفادي أخطاء الأعداد العشرية","للسرعة فقط","للزينة","مطلوب من C"],0,"دقة مالية."),q("realloc لـ؟",["تكبير الذاكرة المحجوزة","حذفها","طباعتها","ترتيبها"],0,"تكبير."),q("ليه enum للأخطاء؟",["أسماء واضحة بدل أرقام سحرية","للسرعة","للحجم","إجباري"],0,"قابلية القراءة."),q("إيه أخطر خطأ ممكن في المشروع؟",["نسيان free أو الوصول برا الحدود","نسيان ;","تغيير الاسم","استخدام enum"],0,"الذاكرة.")],
 ["دوال صغيرة بتعمل حاجة واحدة.","الأخطاء بـ Status.","الذاكرة تتحجز وتتحرر بنظام."],
 "حوّل النظام لحفظ البيانات في ملف نصي بعد ما تتعلم fopen.",
 ["تبني نظام كامل بـ C.","تدير الذاكرة الديناميكية.","تعالج الأخطاء باحتراف."], minutes=60)
