#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار خطتي واقعية /planreal و اتجاه درجاتي /gradetrend (البوت الخاص).

    python yosefbot/tests/planreal_gradetrend_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-pg-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس %d" % i} for i in range(1, 5)]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس %d" % i} for i in range(1, 3)]},
    ])
    st = plus.load()
    st["items"] = {}
    st["grades"] = {}
    st["exams"] = {}
    plus.save(st)

    # ---------- خطتي واقعية
    r = plus.plan_realism(7)
    check("فيه ٦ ملفات", r["left"] == 6, r)
    check("محتاج ٠.٩ يوميًا", abs(r["needed"] - 6 / 7.0) < 0.01, r)
    check("معدلي صفر", r["avg"] == 0, r)

    text = plus.plan_real_text(7)
    check("النص فيه المطلوب", "محتاج" in text, text[:300])
    check("النص فيه معدلك", "فعليًا" in text, text)
    check("النص بيطلب بداية", "/plan" in text, text)

    # خلص ملفين النهارده + امبارح → معدل > 0
    d = dt.date.fromisoformat(plus.today())
    st = plus.load()
    st["items"][plus.key("fiqh", "درس 1")] = {"done": plus.today()}
    st["items"][plus.key("fiqh", "درس 2")] = {"done": plus.today()}
    st["items"][plus.key("alg", "درس 1")] = {"done": (d - dt.timedelta(days=1)).isoformat()}
    plus.save(st)

    r = plus.plan_realism(7)
    check("فاضل ٣", r["left"] == 3, r)
    check("معدل > 0", r["avg"] > 0, r)
    text = plus.plan_real_text(7)
    check("النص فيه الحالة", ("✅" in text or "⚠️" in text or "قريبة" in text), text)

    # ---------- اتجاه درجاتي
    rows = plus.grade_trends()
    check("مفيش اتجاهات", rows == [], rows)
    text = plus.grade_trend_text()
    check("النص بيطلب درجتين", "درجتين" in text, text[:200])

    plus.add_grade("fiqh", "10/20")
    plus.add_grade("fiqh", "14/20")
    plus.add_grade("fiqh", "18/20")
    plus.add_grade("alg", "18/20")
    plus.add_grade("alg", "12/20")

    rows = plus.grade_trends()
    by = {r["sid"]: r for r in rows}
    check("فيه مادتين", len(rows) == 2, rows)
    check("الفقه فوق", by["fiqh"]["arrow"] == "🔼" and by["fiqh"]["diff"] > 0, by["fiqh"])
    check("الجبر تحت", by["alg"]["arrow"] == "🔽" and by["alg"]["diff"] < 0, by["alg"])
    check("الأحسن الأول", rows[0]["sid"] == "fiqh", rows)

    text = plus.grade_trend_text()
    check("النص فيه الفقه", "الفقه" in text, text)
    check("النص فيه التحسن", "بتحسن" in text, text)
    check("النص فيه الوقفة", "وقفة" in text, text)
    check("النص فيه missplan", "/missplan" in text, text)

    # ---------- الأوامر
    res = plus.handle_command("/planreal")
    check("الأمر /planreal شغال", res and res[0] and "خطتك واقعية" in res[0],
          (res or [None])[0])
    res = plus.handle_command("/gradetrend")
    check("الأمر /gradetrend شغال", res and res[0] and "اتجاه درجاتك" in res[0],
          (res or [None])[0])

    hl = plus.help_text()
    for cmd in ("/planreal", "/gradetrend"):
        check("الدليل فيه %s" % cmd, cmd in hl, hl[:200])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات واقعية الخطة واتجاه الدرجات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
