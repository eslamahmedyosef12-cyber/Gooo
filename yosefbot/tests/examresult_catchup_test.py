#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار نتائج الامتحانات وخطة التعويض (البوت الخاص).

    python yosefbot/tests/examresult_catchup_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-er-")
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
    st["plan_assigned"] = {}
    st["exams"] = {}
    st["exam_results"] = {}
    st["targets"] = {}
    plus.save(st)
    return plus.load()


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس %d" % i} for i in range(1, 7)]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس %d" % i} for i in range(1, 3)]},
    ])
    today = dt.date.today()

    # ---------- مفيش نتايج
    reset()
    text = plus.exam_result_text(None)
    check("مفيش نتايج", "مفيش نتايج" in text, text[:80])
    text = plus.exam_result_text("fiqh")
    check("مفيش نتايج لمادة", "مفيش نتايج" in text, text[:80])

    # ---------- تسجيل نتيجة
    ok, msg = plus.add_exam_result("fiqh", "18", "20")
    check("النتيجة اتسجلت", ok and "90%" in msg, msg)
    rows = plus.exam_results("fiqh")
    check("النتيجة محفوظة", len(rows) == 1 and rows[0]["s"] == 18.0, rows)

    # ---------- نتيجة تانية ومقارنة
    plus.add_exam_result("fiqh", "12", "20")
    text = plus.exam_result_text("fiqh")
    check("النص فيه النتيجتين", text.count("%") >= 2, text[:300])
    check("النص فيه الفرق", "الفرق من أول نتيجة" in text, text[:400])

    # ---------- هدف
    plus.set_target("fiqh", 70)
    text = plus.exam_result_text("fiqh")
    check("النص بيقارن بالهدف", "هدفك 70%" in text, text[-200:])

    # ---------- إدخال غلط
    ok, msg = plus.add_exam_result("fiqh", "25", "20")
    check("درجة أكبر من النهاية مرفوضة", not ok, msg)
    ok, msg = plus.add_exam_result("bad", "10", "20")
    check("مادة غلط مرفوضة", not ok, msg)
    ok, msg = plus.add_exam_result("fiqh", "abc", "20")
    check("إدخال مش رقم مرفوض", not ok, msg)

    # ---------- كل المواد
    plus.add_exam_result("alg", "8", "10")
    text = plus.exam_result_text(None)
    check("النص فيه الفقه", "الفقه" in text, text[:300])
    check("النص فيه الجبر", "الجبر" in text)

    # ---------- الأمر
    out = plus.handle_command("/examresult fiqh 15/20", sections=plus.SECTIONS)
    check("أمر /examresult بدرجة", out and "سجلت" in out[0], out and out[0][:80])
    out = plus.handle_command("/examresult fiqh", sections=plus.SECTIONS)
    check("أمر /examresult بمادة", out and "نتايج الفقه" in out[0], out and out[0][:80])
    out = plus.handle_command("/examresult", sections=plus.SECTIONS)
    check("أمر /examresult لكل المواد", out and "نتايج امتحاناتك" in out[0], out and out[0][:80])

    # ---------- خطة التعويض
    reset()
    text = plus.catchup_text()
    check("مفيش متأخرات", "مفيش متأخرات" in text, text[:80])

    st = plus.load()
    old = (today - dt.timedelta(days=4)).isoformat()
    for i in range(1, 6):
        st["plan_assigned"][plus.key("fiqh", "درس %d" % i)] = old
    st["plan_assigned"][plus.key("alg", "درس 1")] = old
    plus.save(st)

    plan = plus.catchup_plan(3)
    check("الخطة اتوزعت", len(plan) >= 2, len(plan))
    total = sum(len(chunk) for _d, chunk in plan)
    check("كل المتأخرات في الخطة", total == 6, total)
    check("أول يوم فيه ملفات", len(plan[0][1]) >= 1, plan[0])
    text = plus.catchup_text()
    check("نص التعويض فيه العدد", "6" in text, text[:200])
    check("نص التعويض فيه أيام", "في اليوم" in text, text[:300])
    out = plus.handle_command("/catchup", sections=plus.SECTIONS)
    check("أمر /catchup شغال", out and "خطة التعويض" in out[0], out and out[0][:80])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        for f in FAILS:
            print(" -", f)
        return 1
    print("كل اختبارات نتائج الامتحانات وخطة التعويض ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
