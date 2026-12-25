#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار عمر أخطائك /missage و مواد من غير درجات جديدة /gradestale (البوت الخاص).

    python yosefbot/tests/missage_gradestale_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-mg-")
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
    st["grades"] = {}
    plus.save(st)

    d = dt.date.fromisoformat(plus.today())

    # ---------- عمر الأخطاء
    a = plus.miss_age()
    check("مفيش أخطاء", a["total"] == 0, a)
    text = plus.miss_age_text()
    check("النص بيطلب غلطة", "/miss fiqh" in text, text[:200])

    plus.add_miss("fiqh", "غفلة")                     # النهارده
    st = plus.load()
    st["misses"].append({"d": (d - dt.timedelta(days=5)).isoformat(),
                         "sid": "fiqh", "why": "نسيان"})
    st["misses"].append({"d": (d - dt.timedelta(days=15)).isoformat(),
                         "sid": "alg", "why": "مش فاهم"})
    st["misses"].append({"d": (d - dt.timedelta(days=45)).isoformat(),
                         "sid": "alg", "why": "غفلة", "f": "درس 1"})
    plus.save(st)

    a = plus.miss_age()
    check("٤ غلطات", a["total"] == 4, a["total"])
    check("واحدة 0-3", a["buckets"]["0-3"] == 1, a["buckets"])
    check("واحدة 4-7", a["buckets"]["4-7"] == 1, a["buckets"])
    check("واحدة 8-30", a["buckets"]["8-30"] == 1, a["buckets"])
    check("واحدة 30+", a["buckets"]["30+"] == 1, a["buckets"])
    check("الأقدم الأول", a["rows"][0]["age"] >= 45, a["rows"][0])

    text = plus.miss_age_text()
    check("النص فيه الإجمالي", "4" in text, text[:300])
    check("النص فيه التحذير", "عدّى عليها شهر" in text, text)
    check("النص فيه missfile", "/missfile" in text, text)

    # مفيش قديم
    st = plus.load()
    st["misses"] = [r for r in st["misses"] if r.get("why") != "غفلة" or
                    r.get("d") == plus.today()]
    plus.save(st)
    text = plus.miss_age_text()
    check("النص بيقول تمام", "مفيش غلطات قديمة" in text, text[:300])

    # ---------- درجات قديمة
    rows = plus.grade_stale(30)
    check("مفيش مواد", rows == [], rows)
    text = plus.grade_stale_text(30)
    check("النص بيقول تمام", "كل المواد فيها درجات حديثة" in text, text[:250])

    st = plus.load()
    st["grades"] = {
        "fiqh": [{"s": 18, "m": 20, "w": 0, "t": "شهري", "d": plus.today()}],
        "alg": [{"s": 12, "m": 20, "w": 0, "t": "قديم",
                 "d": (d - dt.timedelta(days=40)).isoformat()}],
    }
    plus.save(st)

    rows = plus.grade_stale(30)
    check("مادة واحدة", len(rows) == 1 and rows[0]["sid"] == "alg", rows)
    check("عمرها ٤٠", rows[0]["age"] >= 40, rows[0])

    text = plus.grade_stale_text(30)
    check("النص فيه الجبر", "الجبر" in text, text)
    check("النص فيه العمر", "40" in text, text)
    check("النص فيه الأمر", "/grade alg" in text, text)

    # ---------- الأوامر
    res = plus.handle_command("/missage")
    check("الأمر /missage شغال", res and res[0] and "عمر أخطائك" in res[0],
          (res or [None])[0])
    res = plus.handle_command("/gradestale")
    check("الأمر /gradestale شغال", res and res[0] and "من غير درجات جديدة" in res[0],
          (res or [None])[0])

    hl = plus.help_text()
    for cmd in ("/missage", "/gradestale"):
        check("الدليل فيه %s" % cmd, cmd in hl, hl[:200])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات عمر الأخطاء والدرجات القديمة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
