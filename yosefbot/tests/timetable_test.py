#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: جدول الحصص /class و /classes (البوت الخاص).

    python yosefbot/tests/timetable_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-tt-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}, {"t": "الصلاة"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}]},
    ])

    # فاضي
    t = plus.classes_text()
    check("مفيش جدول", "مفيش حصص مسجلة" in t, t[:150])
    check("النهارده فاضي", "مفيش حصص مسجلة النهارده" in plus.today_classes_text(),
          plus.today_classes_text()[:150])

    # أسماء الأيام
    check("الأحد", plus.day_of_key("الأحد") == 6, plus.day_of_key("الأحد"))
    check("الاحد", plus.day_of_key("الاحد") == 6)
    check("sun", plus.day_of_key("sun") == 6)
    check("السبت", plus.day_of_key("السبت") == 5)
    check("مش يوم", plus.day_of_key("بكرة") is None)

    # إضافة
    ok, msg = plus.class_add("الأحد", 2, "fiqh")
    check("اتضافت", ok, msg)
    ok, msg = plus.class_add("sun", 1, "alg")
    check("اتضافت إنجليزي", ok, msg)
    check("مادة غلط", plus.class_add("الأحد", 3, "zzz")[0] is False)
    check("يوم غلط", plus.class_add("بكرة", 1, "fiqh")[0] is False)
    check("حصة صفر", plus.class_add("الأحد", 0, "fiqh")[0] is False)
    check("حصة ١٣", plus.class_add("الأحد", 13, "fiqh")[0] is False)

    # نفس الحصة تتغيّر مش تتكرر
    ok, msg = plus.class_add("الأحد", 2, "alg")
    check("اتغيّرت", ok and "اتغيّرت" in msg, msg)
    check("لسه حصتين", len(plus.class_rows()) == 2, plus.class_rows())

    rows = plus.class_rows()
    check("مرتب باليوم والحصة", [r["p"] for r in rows] == [1, 2], rows)

    t = plus.classes_text()
    check("فيه الأحد", "الأحد" in t, t[:300])
    check("فيه عدد الحصص", "2" in t and "حصة في الأسبوع" in t, t[:400])

    # النهارده
    today_wd = plus.now_local().date().weekday()
    plus.class_add(plus.DAY_AR[today_wd], 4, "fiqh")
    t = plus.today_classes_text()
    check("فيه حصة النهارده", "الحصة 4" in t, t[:400])
    check("فيه الفاضل", "فاضل" in t or "جاهز" in t, t[:400])

    # الحصص بتظهر للنهارده بس
    other = [d for d in plus.WEEK_ORDER if d != today_wd][0]
    plus.class_add(plus.DAY_AR[other], 7, "alg")
    t = plus.today_classes_text()
    check("مش بيخلط الأيام", "الحصة 7" not in t, t[:400])

    # مسح
    n_before = len(plus.class_rows())
    ok, msg = plus.class_del(1)
    check("اتمسحت", ok, msg)
    check("نقصت واحدة", len(plus.class_rows()) == n_before - 1, plus.class_rows())
    check("رقم غلط", plus.class_del(99)[0] is False)
    check("حروف", plus.class_del("س")[0] is False)

    # من الأوامر
    out = plus.handle_command("/class add الاثنين 3 fiqh")
    check("أمر add", out and "اتضافت" in out[0], (out or [None])[0])
    out = plus.handle_command("/classes")
    check("أمر classes", out and "جدول حصصك" in out[0], (out or [None])[0])
    out = plus.handle_command("/class")
    check("أمر class", out and "حصص النهارده" in out[0], (out or [None])[0])
    out = plus.handle_command("/classdel 1")
    check("أمر classdel", out and "اتشالت" in out[0], (out or [None])[0])

    st = plus.load()
    check("محفوظ", isinstance(st.get("timetable"), list) and st["timetable"], st.get("timetable"))

    h = plus.help_text()
    for c in ("/class", "/classes", "/classdel"):
        check("الدليل فيه %s" % c, c in h)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات جدول-الحصص ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
