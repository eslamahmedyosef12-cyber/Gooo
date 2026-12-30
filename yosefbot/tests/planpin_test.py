#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /planpin (تثبيت ملف في الخطة) + /remindlist (كل التذكيرات)."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-pin-")
os.environ["DATA_DIR"] = TMP
os.environ["YOSEF_BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["OWNER_ID"] = "7664967160"
os.environ["RATE_MAX"] = "100000"

import plus  # noqa: E402

FAILS = []


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}, {"t": "الصلاة"}, {"t": "الزكاة"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}, {"t": "الدوال"}]},
    ])

    # ---------- ١) مفيش تثبيت
    txt = plus.plan_pin_text(plus.load())
    check("مفيش مثبت", "مفيش ملفات مثبتة" in txt, txt[:250])

    # ---------- ٢) تثبيت ملف مش موجود
    ok, msg = plus.plan_pin_add("fiqh", "ملف_وهمي", plus.load())
    check("ملف وهمي مرفوض", not ok, msg)

    # ---------- ٣) تثبيت ملف موجود
    ok, msg = plus.plan_pin_add("fiqh", "الوضوء", plus.load())
    check("اتثبت", ok, msg)
    st = plus.load()
    check("المفتاح اتحفظ", plus.key("fiqh", "الوضوء") in st["plan_pin"], st["plan_pin"])

    # ---------- ٤) planauto بيسيب المثبت زي ما هو
    ok2, msg2 = plus.plan_auto(5, plus.load())
    check("التوزيع اشتغل", ok2, msg2)
    st = plus.load()
    pinned_key = plus.key("fiqh", "الوضوء")
    day_before = st["plan_assigned"].get(pinned_key)
    check("المثبت دخل الخطة", bool(day_before), st["plan_assigned"])

    st = plus.load()
    st["plan_assigned"][pinned_key] = "2027-01-15"  # يوم بعيد
    plus.save(st)
    ok3, _ = plus.plan_auto(5, plus.load())
    st = plus.load()
    check("اليوم اتحفظ بعد إعادة التوزيع", st["plan_assigned"].get(pinned_key) == "2027-01-15",
          st["plan_assigned"].get(pinned_key))
    others = [k for k in st["plan_assigned"] if k != pinned_key]
    check("باقي الملفات اتوزعت", len(others) == 4, st["plan_assigned"])

    txt = plus.plan_pin_text(plus.load())
    check("النص فيه الملف", "الوضوء" in txt, txt[:400])
    check("النص فيه التاريخ", "2027-01-15" in txt, txt[:400])

    # ---------- ٥) إلغاء التثبيت
    n = plus.plan_pin_clear(plus.load())
    check("اتشال تثبيت واحد", n == 1, n)
    check("مفيش مثبت بعد الإلغاء", plus.load()["plan_pin"] == {})

    # ---------- ٦) كل التذكيرات
    txt = plus.remind_list_text(plus.load())
    check("النص فيه اليومي", "تذكير المذاكرة اليومي" in txt, txt[:300])
    check("مفيش تذكيرات", "مفيش تذكيرات مضافة" in txt, txt[:400])

    st = plus.load()
    st["reminders"] = [{"at": "18:30", "t": "فقه", "on": True, "last": ""},
                       {"at": "20:00", "t": "جبر", "on": False, "last": ""}]
    st["once_reminders"] = [{"date": (plus.now_local().date() + dt.timedelta(days=2)).isoformat(),
                             "at": "16:00", "t": "مراجعة", "sent": ""}]
    st["remind"]["on"] = False
    plus.save(st)

    d = plus.remind_list(plus.load())
    check("اليومي مقفول", d["on"] is False, d)
    check("٢ تذكيرات يومية", len(d["daily"]) == 2, d["daily"])
    check("تذكير مرة واحدة", len(d["once"]) == 1, d["once"])

    txt = plus.remind_list_text(plus.load())
    check("النص فيه مقفول", "مقفول" in txt, txt[:300])
    check("النص فيه الفقه", "فقه" in txt, txt[:500])
    check("النص فيه مرة واحدة", "مرة واحدة" in txt, txt[:500])

    # ---------- ٧) الأوامر شغالة
    res = plus.handle_command("/planpin")
    check("أمر التثبيت شغال", bool(res and res[0]), res)
    res2 = plus.handle_command("/planpin fiqh الصلاة")
    check("تثبيت من الأمر", bool(res2 and "ثبّت" in res2[0]), res2)
    check("التثبيت اتحفظ", plus.key("fiqh", "الصلاة") in plus.load()["plan_pin"])
    res3 = plus.handle_command("/planpin off")
    check("إلغاء من الأمر", bool(res3 and res3[0]), res3)
    res4 = plus.handle_command("/remindlist")
    check("أمر التذكيرات شغال", bool(res4 and res4[0]), res4)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات تثبيت الخطة والتذكيرات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
