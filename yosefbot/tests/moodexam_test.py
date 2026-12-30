#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /moodexam (طاقتك ونتايج امتحاناتك) + /sleepfocus (نومك وتركيزك)."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-mx-")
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

    # ---------- ١) مفيش بيانات
    txt = plus.mood_exam_text(plus.load())
    check("نص فاضي للطاقة", "/mood 4" in txt, txt[:250])
    txt2 = plus.sleep_focus_text(plus.load())
    check("نص فاضي للنوم", "/sleep 7.5" in txt2, txt2[:250])

    # ---------- ٢) طاقة ونتايج
    d_hi = (t - dt.timedelta(days=2)).isoformat()
    d_lo = (t - dt.timedelta(days=5)).isoformat()
    st = plus.load()
    st["mood"] = {d_hi: 5, d_lo: 2}
    st["exam_results"] = {
        "fiqh": [{"d": d_hi, "s": 19, "m": 20}],
        "alg": [{"d": d_lo, "s": 12, "m": 20}],
    }
    plus.save(st)

    d = plus.mood_exam_rows(plus.load())
    check("امتحان طاقة عالية", d["high"]["n"] == 1, d)
    check("٩٥٪", d["high"]["avg"] == 95.0, d)
    check("امتحان طاقة واطية", d["low"]["n"] == 1, d)
    check("٦٠٪", d["low"]["avg"] == 60.0, d)

    txt = plus.mood_exam_text(plus.load())
    check("النص فيه المقارنة", "نتايجك أعلى" in txt, txt[:600])

    # ---------- ٣) نوم وتركيز
    st = plus.load()
    st["sleep"] = {d_hi: 8.0, d_lo: 5.0}
    st["minutes_by_day"] = {d_hi: 120, d_lo: 40}
    plus.save(st)

    s = plus.sleep_focus_rows(plus.load())
    check("يوم نوم كفاية", s["good_n"] == 1, s)
    check("١٢٠ دقيقة تركيز", s["good"] == 120.0, s)
    check("يوم نوم قليل", s["bad_n"] == 1, s)
    check("٤٠ دقيقة تركيز", s["bad"] == 40.0, s)

    txt = plus.sleep_focus_text(plus.load())
    check("النص فيه النوم بيفرق", "النوم بيفرق معاك" in txt, txt[:600])

    # ---------- ٤) نوم كفاية بس
    st = plus.load()
    st["sleep"] = {d_hi: 8.0}
    st["minutes_by_day"] = {d_hi: 90}
    plus.save(st)
    txt = plus.sleep_focus_text(plus.load())
    check("النص فيه بتنظم نومك", "بتنظم نومك" in txt, txt[:500])

    # ---------- ٥) الأوامر شغالة
    res = plus.handle_command("/moodexam")
    check("أمر الطاقة شغال", bool(res and res[0]), res)
    res2 = plus.handle_command("/sleepfocus")
    check("أمر النوم شغال", bool(res2 and res2[0]), res2)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات الطاقة والنتايج والنوم والتركيز ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
