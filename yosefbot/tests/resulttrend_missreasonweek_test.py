#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: اتجاه نتايجك /resulttrend + نوع الغلطة أسبوع بأسبوع /missreasonweek (البوت الخاص).

    python yosefbot/tests/resulttrend_missreasonweek_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-rt-")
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

    # ---------- اتجاه النتايج
    check("من غير نتايج", "مفيش نتايج امتحانات" in plus.result_trend_text(st),
          plus.result_trend_text(st)[:200])

    st["exam_results"] = {
        "fiqh": [{"d": iso(-30), "s": 60, "m": 100}, {"d": iso(-10), "s": 80, "m": 100}],
        "alg": [{"d": iso(-20), "s": 90, "m": 100}, {"d": iso(-5), "s": 70, "m": 100}],
    }
    plus.save(st)
    st = plus.load()

    rows = {r["sid"]: r for r in plus.result_trend(st)}
    check("مادتين", len(rows) == 2, rows)
    check("الفقه اتحسن ٢٠", abs(rows["fiqh"]["diff"] - 20.0) < 1e-9, rows["fiqh"])
    check("الجبر نزل ٢٠", abs(rows["alg"]["diff"] + 20.0) < 1e-9, rows["alg"])
    check("الأحسن أول", plus.result_trend(st)[0]["sid"] == "fiqh", plus.result_trend(st)[0])

    txt = plus.result_trend_text(st)
    check("النص فيه بتحسن", "بتحسن في" in txt, txt[:500])
    check("النص فيه بتنزل", "بتنزل في" in txt, txt[:500])
    check("النص فيه الفقه", "الفقه" in txt, txt[:400])

    st["exam_results"] = {"fiqh": [{"d": iso(-3), "s": 75, "m": 100}]}
    plus.save(st)
    st = plus.load()
    txt = plus.result_trend_text(st)
    check("نتيجة واحدة", "نتيجة واحدة" in txt, txt[:400])

    # ---------- نوع الغلطة أسبوع بأسبوع
    check("من غير غلطات", "مفيش غلطات مسجلة" in plus.miss_reason_week_text(st),
          plus.miss_reason_week_text(st)[:200])

    st["misses"] = [
        {"d": iso(0), "sid": "fiqh", "why": "غفلة"},
        {"d": iso(-1), "sid": "fiqh", "why": "غفلة"},
        {"d": iso(-2), "sid": "alg", "why": "نسيان"},
        {"d": iso(-8), "sid": "fiqh", "why": "مش فاهم"},
        {"d": iso(-9), "sid": "alg", "why": "غفلة"},
        {"d": iso(-10), "sid": "alg", "why": "غفلة"},
    ]
    plus.save(st)
    st = plus.load()

    rows = plus.miss_reason_week(st=st)
    check("أسبوعين", len(rows) == 2, rows)
    check("الحالي ٣ غلطات", rows[0]["total"] == 3, rows[0])
    check("أكتر سبب غفلة", rows[0]["top"][0] == ("غفلة", 2), rows[0]["top"])
    check("اللي فات ٣ غلطات", rows[1]["total"] == 3, rows[1])

    txt = plus.miss_reason_week_text(st)
    check("النص فيه غفلة", "غفلة" in txt, txt[:400])
    check("النص فيه نفس العدد", "نفس عدد الغلطات" in txt, txt[:500])

    st["misses"] = [{"d": iso(0), "sid": "fiqh", "why": "غفلة"},
                    {"d": iso(-8), "sid": "alg", "why": "غفلة"},
                    {"d": iso(-9), "sid": "alg", "why": "نسيان"}]
    plus.save(st)
    st = plus.load()
    txt = plus.miss_reason_week_text(st)
    check("النص فيه قلت", "قلت" in txt, txt[:500])

    # ---------- الأوامر موصولة
    for cmd in ("/resulttrend", "/missreasonweek"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, bool(res) and bool(res[0]), (res or [""])[0][:80])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الاتجاه وأسباب الغلط ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
