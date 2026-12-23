#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار خطة المادة قبل الامتحان (البوت الخاص).

    python yosefbot/tests/examplan_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-ep-")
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


def reset():
    st = plus.load()
    st["items"] = {}
    st["exams"] = {}
    plus.save(st)
    return plus.load()


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس %d" % i} for i in range(1, 11)]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس %d" % i} for i in range(1, 4)]},
    ])

    # ---------- من غير امتحان
    reset()
    p = plus.exam_plan_subject("fiqh")
    check("من غير امتحان مفيش أيام", p["days"] is None, p["days"])
    check("فاضل ١٠ ملفات", p["left"] == 10, p["left"])
    text = plus.examplan_text("fiqh")
    check("النص بيقول مفيش امتحان", "مفيش امتحان" in text, text[:120])

    # ---------- امتحان بعد ٥ أيام، ٧ ملفات فاضلة
    reset()
    for i in range(1, 4):
        plus.mark("fiqh", "درس %d" % i)
    plus.set_exam("fiqh", (dt.date.today() + dt.timedelta(days=5)).isoformat())
    p = plus.exam_plan_subject("fiqh")
    check("فاضل ٧ ملفات", p["left"] == 7, p["left"])
    check("لازم ٢ في اليوم", p["need"] == 2, p["need"])
    check("أيام الامتحان ٥", p["days"] == 5, p["days"])

    text = plus.examplan_text("fiqh")
    check("النص فيه لازم", "لازم تعمل" in text, text[:200])
    check("النص فيه النهارده", "النهارده" in text)
    check("النص فيه أول ملف", "درس 4" in text, text[-300:])

    # ---------- معدل بطيء: متأخر
    st = plus.load()
    for i in range(1, 4):
        rec = st["items"].setdefault(plus.key("fiqh", "درس %d" % i), {})
        rec["done"] = (dt.date.today() - dt.timedelta(days=1)).isoformat()
    plus.save(st)
    p = plus.exam_plan_subject("fiqh")
    check("المعدل اتحسب", p["rate"] > 0, p["rate"])
    check("متأخر عن الامتحان", p["late_days"] and p["late_days"] > 0, p["late_days"])
    text = plus.examplan_text("fiqh")
    check("النص بيحذر من التأخير", "متأخر" in text, text[:400])

    # ---------- مادة خلصت
    reset()
    for i in range(1, 11):
        plus.mark("fiqh", "درس %d" % i)
    plus.set_exam("fiqh", (dt.date.today() + dt.timedelta(days=2)).isoformat())
    p = plus.exam_plan_subject("fiqh")
    check("المادة خلصت", p["left"] == 0 and p["on_track"] is True, (p["left"], p["on_track"]))
    text = plus.examplan_text("fiqh")
    check("رسالة الخلاص", "خلّصت كل ملفات" in text, text[:200])

    # ---------- جدول كل المواد
    reset()
    plus.set_exam("fiqh", (dt.date.today() + dt.timedelta(days=4)).isoformat())
    plus.set_exam("alg", (dt.date.today() + dt.timedelta(days=9)).isoformat())
    text = plus.examplan_text(None)
    check("الجدول فيه الفقه", "الفقه" in text, text[:200])
    check("الجدول فيه الجبر", "الجبر" in text)
    check("الجدول فيه عدد المتأخر", "محتاجة تسريع" in text or "على المسار" in text, text[-200:])

    # ---------- الأمر نفسه
    out = plus.handle_command("/examplan fiqh", sections=plus.SECTIONS)
    check("أمر /examplan بمادة", out and "خطة الفقه" in out[0], out and out[0][:80])
    out = plus.handle_command("/examplan", sections=plus.SECTIONS)
    check("أمر /examplan لكل المواد", out and "خطط المواد" in out[0], out and out[0][:80])
    out = plus.handle_command("/examplan bad", sections=plus.SECTIONS)
    check("مادة غلط بتترفض", out and "مش موجودة" in out[0], out and out[0][:80])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        for f in FAILS:
            print(" -", f)
        return 1
    print("كل اختبارات خطة المادة قبل الامتحان ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
