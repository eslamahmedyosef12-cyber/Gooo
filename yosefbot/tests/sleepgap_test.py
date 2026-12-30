#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /sleepgap + /focusbyday في البوت الخاص."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-slg-")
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
    plus.update_sections([{"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}]}])
    t = plus.now_local().date()

    # ---------- 1) سجل النوم
    txt = plus.sleep_gap_text(plus.load())
    check("من غير نوم بيقول", "/sleep 7.5" in txt, txt[:200])

    st = plus.load()
    st["sleep"] = {(t - dt.timedelta(days=i)).isoformat(): 5.0 if i % 2 else 7.5
                   for i in range(6)}
    st["sleep_goal"] = 7.0
    plus.save(st)

    rows = plus.sleep_gap_rows(plus.load())
    check("١٤ يوم", len(rows) == 14, len(rows))
    check("٦ مسجلين", len([r for r in rows if r["hours"] is not None]) == 6, rows)
    txt = plus.sleep_gap_text(plus.load())
    check("النص فيه المتوسط", "متوسط" in txt, txt[:300])
    check("النص فيه أيام ناقصة", "أيام من غير تسجيل" in txt, txt[:400])
    check("النص فيه ليالي قصيرة", "أقل من ٦" in txt, txt[:500])

    # ---------- 2) تركيزك حسب اليوم
    txt = plus.focus_by_day_text(plus.load())
    check("من غير جلسات بيقول", "/focus 25" in txt, txt[:160])

    d1 = t
    d2 = t - dt.timedelta(days=1)
    while d2.weekday() == d1.weekday():
        d2 -= dt.timedelta(days=1)
    st = plus.load()
    st["sessions_log"] = [
        {"ts": d1.isoformat() + "T10:00:00", "min": 60},
        {"ts": d2.isoformat() + "T10:00:00", "min": 20},
    ]
    plus.save(st)

    rows = plus.focus_by_day_rows(plus.load())
    check("٧ أيام", len(rows) == 7, len(rows))
    check("الأول ٦٠", rows[0]["min"] == 60, rows[:2])
    check("اسم اليوم صح", rows[0]["name"] == plus.DAY_NAMES[d1.weekday()], rows[0])
    txt = plus.focus_by_day_text(plus.load())
    check("النص فيه أقوى يوم", "أقوى يوم" in txt, txt[:400])
    check("النص فيه أيام من غير تركيز", "من غير تركيز" in txt, txt[:500])

    res = plus.handle_command("/sleepgap")
    check("أمر النوم شغال", bool(res and res[0]), res)
    res2 = plus.handle_command("/focusbyday")
    check("أمر التركيز شغال", bool(res2 and res2[0]), res2)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات سجل النوم والتركيز بالأيام ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
