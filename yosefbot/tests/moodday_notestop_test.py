#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: طاقتك حسب يوم الأسبوع /moodday + أنهي ملاحظات بتشتغل /notestop (البوت الخاص).

    python yosefbot/tests/moodday_notestop_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-md-")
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

    # ---------- طاقتك حسب يوم الأسبوع
    check("من غير طاقة", "مفيش طاقة مسجلة" in plus.mood_day_text(st),
          plus.mood_day_text(st)[:200])

    # نلاقي يومين مختلفين في الأسبوع
    sat = plus.week_start_sat(td)          # السبت
    mon = sat + dt.timedelta(days=2)       # الاثنين
    st["mood"] = {sat.isoformat(): 5, mon.isoformat(): 2}
    plus.save(st)
    st = plus.load()

    rows = plus.mood_day(st)
    check("٧ أيام", len(rows) == 7, len(rows))
    check("السبت الأول", rows[0]["name"] == "السبت", rows[0])
    check("السبت طاقته ٥", rows[0]["avg"] == 5.0 and rows[0]["n"] == 1, rows[0])
    check("الاثنين التالت", rows[2]["name"] == "الاثنين", rows[2])
    check("الاثنين طاقته ٢", rows[2]["avg"] == 2.0, rows[2])
    check("باقي الأيام صفر", sum(1 for r in rows if r["n"] == 0) == 5, rows)

    txt = plus.mood_day_text(st)
    check("النص فيه السبت", "السبت" in txt, txt[:400])
    check("النص فيه أحسن يوم", "أحسن يوم طاقة" in txt, txt[:500])
    check("النص فيه أقل يوم", "أقل يوم" in txt, txt[:600])

    # ---------- أنهي ملاحظات بتشتغل
    check("من غير ملاحظات", "مفيش ملاحظات مكتوبة" in plus.notes_top_text(st),
          plus.notes_top_text(st)[:200])

    st["notes"] = {"fiqh::درس 1": "ملاحظة ١", "fiqh::درس 2": "ملاحظة ٢",
                   "alg::درس 1": "ملاحظة ٣"}
    st["notes_srs"] = {
        "fiqh::درس 1": {"due": td.isoformat(), "reps": 3, "last": td.isoformat()},
        "fiqh::درس 2": {"due": td.isoformat(), "reps": 1, "last": td.isoformat()},
    }
    plus.save(st)
    st = plus.load()

    rows = {r["sid"]: r for r in plus.notes_top(st)}
    check("مادتين", len(rows) == 2, rows)
    check("الفقه ٢ ملاحظات", rows["fiqh"]["notes"] == 2, rows["fiqh"])
    check("الفقه متوسط ٢", abs(rows["fiqh"]["avg_reps"] - 2.0) < 1e-9, rows["fiqh"])
    check("الفقه ١٠٠٪ اتراجعت", rows["fiqh"]["pct"] == 100, rows["fiqh"])
    check("الجبر ٠٪", rows["alg"]["pct"] == 0, rows["alg"])
    check("الفقه الأول", plus.notes_top(st)[0]["sid"] == "fiqh", plus.notes_top(st)[0])

    txt = plus.notes_top_text(st)
    check("النص فيه الفقه", "الفقه" in txt, txt[:400])
    check("النص فيه متوسط", "متوسط" in txt, txt[:500])
    check("النص فيه ما اتراجعتش", "ما اتراجعتش" in txt, txt[:600])

    # ---------- الأوامر موصولة
    for cmd in ("/moodday", "/notestop"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, bool(res) and bool(res[0]), (res or [""])[0][:80])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الطاقة اليومية والملاحظات الناجحة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
