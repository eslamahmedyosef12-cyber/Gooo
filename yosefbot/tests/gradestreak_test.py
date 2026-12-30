#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /gradestreak + /feelavg في البوت الخاص."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-gs-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}]},
    ])
    t = plus.now_local().date()

    # ---------- 1) سلسلة تسجيل الدرجات
    txt = plus.grade_streak_text(plus.load())
    check("من غير درجات بيقول", "/grade fiqh" in txt, txt[:200])

    st = plus.load()
    st["grades"] = {"fiqh": [
        {"s": 18, "m": 20, "w": 0, "t": "أ", "d": t.isoformat()},
        {"s": 16, "m": 20, "w": 0, "t": "ب", "d": (t - dt.timedelta(days=7)).isoformat()},
        {"s": 15, "m": 20, "w": 0, "t": "ج", "d": (t - dt.timedelta(days=14)).isoformat()},
    ]}
    plus.save(st)

    rows = plus.grade_streak_rows(plus.load(), 12)
    check("١٢ أسبوع", len(rows) == 12, len(rows))
    check("٣ أسابيع فيها درجات", len([r for r in rows if r["n"]]) == 3, rows[:4])
    txt = plus.grade_streak_text(plus.load())
    check("النص فيه السلسلة", "سلسلتك الحالية" in txt, txt[:300])
    check("النص فيه ٣", "3" in txt, txt[:300])

    # ---------- 2) الإحساس مقابل الأرقام
    txt = plus.feel_avg_text(plus.load())
    check("من غير إحساس بيقول", "/examfeel" in txt, txt[:200])

    st = plus.load()
    st["exam_feel"] = {"fiqh": {"f": "easy", "d": t.isoformat()},
                       "alg": {"f": "hard", "d": t.isoformat()}}
    st["exam_results"] = {"fiqh": [{"d": t.isoformat(), "s": 18, "m": 20}],
                          "alg": [{"d": t.isoformat(), "s": 10, "m": 20}]}
    plus.save(st)

    rows = plus.feel_avg_rows(plus.load())
    kinds = {r["kind"]: r for r in rows}
    check("سهل 90", int(round(kinds["easy"]["avg"])) == 90, kinds.get("easy"))
    check("صعب 50", int(round(kinds["hard"]["avg"])) == 50, kinds.get("hard"))
    txt = plus.feel_avg_text(plus.load())
    check("النص فيه إحساسك مظبوط", "إحساسك مظبوط" in txt, txt[:400])
    check("النص فيه ٤٠ نقطة", "40" in txt, txt[:400])

    res = plus.handle_command("/gradestreak")
    check("أمر السلسلة شغال", bool(res and res[0]), res)
    res2 = plus.handle_command("/feelavg")
    check("أمر الإحساس شغال", bool(res2 and res2[0]), res2)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات سلسلة الدرجات والإحساس ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
