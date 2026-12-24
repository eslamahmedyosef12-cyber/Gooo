#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار ملخص الأسبوع /recap و أسباب الأخطاء أسبوعيًا /missweek (البوت الخاص).

    python yosefbot/tests/recap_missweek_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-rm-")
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
    st["items"] = {}
    st["grades"] = {}
    st["minutes_by_day"] = {}
    st["mood"] = {}
    st["misses"] = []
    st["distractions"] = []
    st["daily_goal"] = {"files": 1}
    plus.save(st)

    d = plus.dt.date.fromisoformat(plus.today())

    # ---------- ملخص أسبوع فاضي
    r = plus.recap_stats(7)
    check("فاضي", r["files"] == 0 and r["minutes"] == 0, r)
    text = plus.recap_text(7)
    check("النص بيحفّز", "الأسبوع فاضي" in text, text[:250])

    # ---------- ملخص فيه نشاط
    st = plus.load()
    st["items"][plus.key("fiqh", "درس 1")] = {"done": (d - dt.timedelta(days=1)).isoformat()}
    st["items"][plus.key("fiqh", "درس 2")] = {"done": plus.today()}
    st["items"][plus.key("alg", "درس 1")] = {"done": (d - dt.timedelta(days=20)).isoformat()}
    st["minutes_by_day"] = {
        (d - dt.timedelta(days=1)).isoformat(): 45,
        plus.today(): 30,
        (d - dt.timedelta(days=30)).isoformat(): 120,
    }
    st["mood"] = {plus.today(): 4, (d - dt.timedelta(days=1)).isoformat(): 2}
    plus.save(st)
    plus.add_grade("fiqh", "18/20")
    plus.add_miss("fiqh", "غفلة")
    plus.add_distraction("الموبايل", 10)

    r = plus.recap_stats(7)
    check("ملفين", r["files"] == 2, r)
    check("٧٥ دقيقة", r["minutes"] == 75, r)
    check("درجة واحدة", r["grades"] == 1, r)
    check("غلطة واحدة", r["misses"] == 1, r)
    check("مشتت واحد", r["distractions"] == 1, r)
    check("متوسط الطاقة ٣", abs(r["mood_avg"] - 3.0) < 0.01, r)

    text = plus.recap_text(7)
    check("النص فيه الملفات", "2" in text, text[:400])
    check("النص فيه التركيز", "75" in text, text)
    check("النص فيه المشتتات", "مشتتات" in text, text)
    check("النص فيه الخطوات", "خطوات" in text, text)

    # ---------- أسباب الأخطاء أسبوعيًا
    w = plus.miss_week(7)
    check("أسبوع واحد غلطة", w["now_total"] == 1, w)
    check("مفيش قبل", w["before_total"] == 0, w)
    text = plus.miss_week_text(7)
    check("النص فيه الغفلة", "غفلة" in text, text)
    check("النص فيه المقارنة", "الأسبوع ده" in text, text)

    # غلطة الأسبوع اللي فات
    st = plus.load()
    old = (d - dt.timedelta(days=10)).isoformat()
    st["misses"].append({"d": old, "sid": "fiqh", "why": "نسيان"})
    st["misses"].append({"d": old, "sid": "alg", "why": "غفلة"})
    plus.save(st)
    w = plus.miss_week(7)
    check("قبل ٢", w["before_total"] == 2, w)
    check("الغفلة ثابتة", [x for x in w["rows"] if x["why"] == "غفلة"][0]["delta"] == 0, w["rows"])
    check("النسيان نزل", [x for x in w["rows"] if x["why"] == "نسيان"][0]["delta"] == -1, w["rows"])
    text = plus.miss_week_text(7)
    check("النص فيه نسيان", "نسيان" in text, text)

    # ---------- الأوامر
    res = plus.handle_command("/recap")
    check("الأمر /recap شغال", res and res[0] and "ملخص آخر" in res[0], (res or [None])[0])
    res = plus.handle_command("/missweek")
    check("الأمر /missweek شغال", res and res[0] and "أسباب أخطائك" in res[0],
          (res or [None])[0])

    hl = plus.help_text()
    for cmd in ("/recap", "/missweek"):
        check("الدليل فيه %s" % cmd, cmd in hl, hl[:200])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات ملخص الأسبوع وأسباب الأخطاء الأسبوعية ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
