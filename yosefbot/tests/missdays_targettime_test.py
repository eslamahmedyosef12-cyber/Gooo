#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار غلطاتك يوم بيوم /missdays و هدفي والوقت الباقي /targettime (البوت الخاص).

    python yosefbot/tests/missdays_targettime_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-mt-")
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
    st["misses"] = []
    st["targets"] = {}
    st["exams"] = {}
    st["grades"] = {}
    plus.save(st)

    d = dt.date.fromisoformat(plus.today())

    # ---------- غلطاتك يوم بيوم
    rows = plus.miss_days(7)
    check("٧ أيام", len(rows) == 7, rows)
    check("كله صفر", all(r["n"] == 0 for r in rows), rows)
    text = plus.miss_days_text(7)
    check("النص بيطلب تسجيل", "/miss fiqh" in text, text[:200])

    plus.add_miss("fiqh", "غفلة")
    plus.add_miss("fiqh", "غفلة")
    st = plus.load()
    st["misses"].append({"d": (d - dt.timedelta(days=2)).isoformat(), "sid": "alg", "why": "نسيان"})
    plus.save(st)

    rows = plus.miss_days(7)
    check("النهارده ٢", rows[-1]["n"] == 2, rows[-1])
    check("قبل يومين ١", rows[-3]["n"] == 1, rows[-3])
    check("إجمالي ٣", sum(r["n"] for r in rows) == 3, rows)

    text = plus.miss_days_text(7)
    check("النص فيه الإجمالي", "3" in text, text[:400])
    check("النص فيه البار", "█" in text, text)

    # ---------- هدفي والوقت الباقي
    rows = plus.target_time()
    check("مفيش أهداف", rows == [], rows)
    text = plus.target_time_text()
    check("النص بيطلب هدف", "/target fiqh" in text, text[:200])

    plus.set_target("fiqh", 90)
    plus.add_grade("fiqh", "18/20")
    plus.add_grade("fiqh", "18/20")
    plus.set_exam("fiqh", (d + dt.timedelta(days=5)).isoformat())

    rows = plus.target_time()
    check("هدف واحد", len(rows) == 1 and rows[0]["sid"] == "fiqh", rows)
    check("فاضل ٥ أيام", rows[0]["days"] == 5, rows[0])
    check("محتاج درجة", rows[0]["needed"] is not None, rows[0])

    text = plus.target_time_text()
    check("النص فيه المادة", "الفقه" in text, text[:300])
    check("النص فيه الأيام", "5" in text, text)
    check("النص فيه sprint", "/sprint" in text, text)

    # هدف متحقق
    st = plus.load()
    st["targets"]["alg"] = 40
    st["grades"]["alg"] = [{"s": 18, "m": 20, "w": 0, "t": "", "d": plus.today()}]
    plus.save(st)
    rows = plus.target_time()
    alg = [r for r in rows if r["sid"] == "alg"][0]
    check("الجبر في الهدف", alg["needed"] is not None and alg["needed"] <= 0, alg)
    text = plus.target_time_text()
    check("النص فيه في الهدف", "في الهدف" in text, text)

    # ---------- الأوامر
    res = plus.handle_command("/missdays")
    check("الأمر /missdays شغال", res and res[0] and "يوم بيوم" in res[0],
          (res or [None])[0])
    res = plus.handle_command("/targettime")
    check("الأمر /targettime شغال", res and res[0] and "هدفك والوقت الباقي" in res[0],
          (res or [None])[0])

    hl = plus.help_text()
    for cmd in ("/missdays", "/targettime"):
        check("الدليل فيه %s" % cmd, cmd in hl, hl[:200])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الغلطات اليومية والهدف مع الوقت ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
