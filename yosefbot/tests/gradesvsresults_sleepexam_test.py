#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: درجاتي في الاتنين /gradesvsresults + نومك قبل الامتحان /sleepexam (البوت الخاص).

    python yosefbot/tests/gradesvsresults_sleepexam_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-gv-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس %d" % i} for i in range(1, 4)]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس %d" % i} for i in range(1, 3)]},
    ])
    st = plus.load()
    td = plus.now_local().date()
    iso = lambda i: (td + dt.timedelta(days=i)).isoformat()  # noqa: E731

    # ---------- درجاتي في الاتنين
    check("من غير درجات", "مفيش درجات مسجلة" in plus.grades_vs_results_text(st),
          plus.grades_vs_results_text(st)[:200])

    st["grades"] = {
        "fiqh": [{"s": 18, "m": 20, "w": 0, "t": "", "d": iso(-5)},
                 {"s": 19, "m": 20, "w": 0, "t": "", "d": iso(-3)}],
        "alg": [{"s": 8, "m": 10, "w": 0, "t": "", "d": iso(-2)}],
    }
    st["exam_results"] = {
        "fiqh": [{"d": iso(-1), "s": 60, "m": 100}],
        "alg": [{"d": iso(-4), "s": 9, "m": 10}],
    }
    plus.save(st)
    st = plus.load()

    rows = {r["sid"]: r for r in plus.grades_vs_results(st)}
    check("مادتين", len(rows) == 2, rows)
    check("الفقه يومي ٩٢.٥", abs(rows["fiqh"]["grades"] - 92.5) < 1e-9, rows["fiqh"])
    check("الفقه امتحان ٦٠", abs(rows["fiqh"]["exams"] - 60.0) < 1e-9, rows["fiqh"])
    check("فرق الفقه -٣٢.٥", abs(rows["fiqh"]["gap"] + 32.5) < 1e-9, rows["fiqh"])
    check("الجبر فرق +١٠", abs(rows["alg"]["gap"] - 10.0) < 1e-9, rows["alg"])
    check("الأكبر فرقًا الأول", plus.grades_vs_results(st)[0]["sid"] == "fiqh",
          plus.grades_vs_results(st)[0])

    txt = plus.grades_vs_results_text(st)
    check("النص فيه الفقه", "الفقه" in txt, txt[:400])
    check("النص فيه اليومي والامتحانات", "يومي" in txt and "امتحانات" in txt, txt[:400])
    check("النص بيحذر من التوتر", "بتتوتر" in txt, txt[:600])

    # ---------- نومك قبل الامتحان
    st["exam_results"] = {}
    plus.save(st)
    st = plus.load()
    check("من غير نتايج", "مفيش نتايج امتحانات" in plus.sleep_exam_text(st),
          plus.sleep_exam_text(st)[:200])

    st["sleep"] = {iso(-2): 8.0, iso(-6): 7.5, iso(-5): 5.0}
    st["exam_results"] = {
        "fiqh": [{"d": iso(-1), "s": 80, "m": 100}],
        "alg": [{"d": iso(-4), "s": 50, "m": 100}],
    }
    plus.save(st)
    st = plus.load()

    rows = plus.sleep_before_exams(st)
    check("نتيجتين", len(rows) == 2, rows)
    check("نوم الليلة اللي قبل الامتحان", [r for r in rows if r["sid"] == "fiqh"][0]["h"] == 8.0,
          rows)
    check("التاني ٥ ساعات", [r for r in rows if r["sid"] == "alg"][0]["h"] == 5.0, rows)

    txt = plus.sleep_exam_text(st)
    check("النص فيه ساعات النوم", "8.0 ساعة" in txt, txt[:500])
    check("النص فيه المقارنة", "متوسط" in txt, txt[:600])
    check("النص فيه الفرق", "أعلى بـ" in txt or "الفرق صغير" in txt or "مش متأثرة" in txt,
          txt[:700])

    st["sleep"] = {}
    plus.save(st)
    st = plus.load()
    txt = plus.sleep_exam_text(st)
    check("من غير نوم مسجل", "سجّل نومك" in txt, txt[:400])

    # ---------- الأوامر موصولة
    for cmd in ("/gradesvsresults", "/sleepexam"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, bool(res) and bool(res[0]), (res or [""])[0][:80])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات المقارنة والنوم قبل الامتحان ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
