#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /gradeday + /doubtspeed في البوت الخاص."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-gd-")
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

    # ---------- 1) أيام الدرجات
    txt = plus.grade_day_text(plus.load())
    check("من غير درجات بيقول", "/grade fiqh" in txt, txt[:200])

    # نلاقي يومين مختلفين
    d1 = t
    d2 = t - dt.timedelta(days=1)
    while d2.weekday() == d1.weekday():
        d2 -= dt.timedelta(days=1)
    st = plus.load()
    st["grades"] = {"fiqh": [
        {"s": 18, "m": 20, "w": 0, "t": "أ", "d": d1.isoformat()},
        {"s": 17, "m": 20, "w": 0, "t": "ب", "d": d1.isoformat()},
        {"s": 16, "m": 20, "w": 0, "t": "ج", "d": d2.isoformat()},
    ]}
    plus.save(st)

    rows = plus.grade_day_rows(plus.load())
    check("٧ أيام", len(rows) == 7, len(rows))
    check("الأول فيه ٢", rows[0]["n"] == 2, rows[:2])
    check("اسم اليوم صح", rows[0]["name"] == plus.DAY_NAMES[d1.weekday()], rows[0])
    txt = plus.grade_day_text(plus.load())
    check("النص فيه أكتر يوم", "أكتر يوم" in txt, txt[:400])
    check("النص فيه اسم اليوم", plus.DAY_NAMES[d1.weekday()] in txt, txt[:400])

    # ---------- 2) سرعة إغلاق الأسئلة
    txt = plus.doubt_speed_text(plus.load())
    check("من غير أسئلة بيقول", "/doubt fiqh" in txt, txt[:200])

    st = plus.load()
    st["doubts"] = [
        {"d": (t - dt.timedelta(days=5)).isoformat(), "sid": "fiqh",
         "q": "سؤال ١", "done": (t - dt.timedelta(days=3)).isoformat()},
        {"d": (t - dt.timedelta(days=4)).isoformat(), "sid": "alg",
         "q": "سؤال ٢", "done": (t - dt.timedelta(days=3)).isoformat()},
        {"d": (t - dt.timedelta(days=1)).isoformat(), "sid": "alg",
         "q": "سؤال ٣", "done": ""},
    ]
    plus.save(st)

    rows = plus.doubt_speed_rows(plus.load())
    check("سؤالين مقفولين", len(rows) == 2, rows)
    check("المتوسط ١.٥", abs(sum(r["gap"] for r in rows) / len(rows) - 1.5) < 0.01, rows)
    txt = plus.doubt_speed_text(plus.load())
    check("النص فيه المتوسط", "متوسط" in txt, txt[:300])
    check("النص فيه مفتوح", "مفتوح" in txt, txt[:400])

    res = plus.handle_command("/gradeday")
    check("أمر الأيام شغال", bool(res and res[0]), res)
    res2 = plus.handle_command("/doubtspeed")
    check("أمر السرعة شغال", bool(res2 and res2[0]), res2)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات أيام الدرجات وسرعة الأسئلة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
