#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار اتجاه طاقتي /moodtrend و آخر جلسة /focusgap (البوت الخاص).

    python yosefbot/tests/moodtrend_focusgap_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-mf-")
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
    st = plus.load()
    st["mood"] = {}
    st["minutes_by_day"] = {}
    st["sessions_log"] = []
    plus.save(st)

    d = dt.date.fromisoformat(plus.today())

    # ---------- اتجاه الطاقة
    rows = plus.mood_trend(4)
    check("٤ أسابيع", len(rows) == 4, rows)
    check("كله فاضي", all(r["days"] == 0 for r in rows), rows)
    text = plus.mood_trend_text(4)
    check("النص بيطلب mood", "/mood" in text, text[:200])

    st = plus.load()
    st["mood"] = {
        plus.today(): 5,
        (d - dt.timedelta(days=1)).isoformat(): 3,
        (d - dt.timedelta(days=8)).isoformat(): 2,
        (d - dt.timedelta(days=9)).isoformat(): 2,
    }
    st["minutes_by_day"] = {plus.today(): 40, (d - dt.timedelta(days=1)).isoformat(): 20}
    plus.save(st)

    rows = plus.mood_trend(4)
    check("الأسبوع الحالي يومين", rows[0]["days"] == 2, rows[0])
    check("متوسط ٤", abs(rows[0]["avg"] - 4.0) < 0.01, rows[0])
    check("٦٠ دقيقة", rows[0]["minutes"] == 60, rows[0])
    check("الأسبوع اللي فات ٢", rows[1]["days"] == 2, rows[1])
    check("متوسطه ٢", abs(rows[1]["avg"] - 2.0) < 0.01, rows[1])

    text = plus.mood_trend_text(4)
    check("النص فيه النسبة", "من ٥" in text, text[:400])
    check("النص فيه التحسن", "بتحسن" in text, text)

    # ---------- آخر جلسة
    g = plus.focus_gap()
    check("مفيش جلسات", g["days"] is None and g["count"] == 0, g)
    text = plus.focus_gap_text()
    check("النص بيطلب جلسة", "/focus 25" in text, text[:200])

    st = plus.load()
    st["sessions_log"] = [
        {"ts": plus.today() + "T10:00:00", "min": 25},
        {"ts": (d - dt.timedelta(days=4)).isoformat() + "T09:00:00", "min": 50},
    ]
    plus.save(st)

    g = plus.focus_gap()
    check("آخر جلسة النهارده", g["days"] == 0, g)
    check("٢ جلسات", g["count"] == 2, g)
    check("أطول ٥٠", g["best_min"] == 50, g)
    text = plus.focus_gap_text()
    check("النص فيه النهارده", "النهارده" in text, text[:250])

    # آخر جلسة من ٤ أيام
    st = plus.load()
    st["sessions_log"] = [{"ts": (d - dt.timedelta(days=4)).isoformat() + "T09:00:00",
                           "min": 50}]
    plus.save(st)
    g = plus.focus_gap()
    check("٤ أيام", g["days"] == 4, g)
    text = plus.focus_gap_text()
    check("النص فيه عدد الأيام", "4" in text, text[:250])
    check("النص فيه نصيحة الرجوع", "١٠ دقايق" in text, text)

    # ---------- الأوامر
    res = plus.handle_command("/moodtrend")
    check("الأمر /moodtrend شغال", res and res[0] and "اتجاه طاقتك" in res[0],
          (res or [None])[0])
    res = plus.handle_command("/focusgap")
    check("الأمر /focusgap شغال", res and res[0] and "آخر جلسة تركيز" in res[0],
          (res or [None])[0])

    hl = plus.help_text()
    for cmd in ("/moodtrend", "/focusgap"):
        check("الدليل فيه %s" % cmd, cmd in hl, hl[:200])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات اتجاه الطاقة وآخر جلسة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
