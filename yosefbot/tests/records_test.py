#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار «أفضل أرقامك» /records (البوت الخاص).

    python yosefbot/tests/records_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-rec-")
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


def reset():
    st = plus.load()
    st["items"] = {}
    st["grades"] = {}
    st["exam_results"] = {}
    st["sessions_log"] = []
    st["minutes_by_day"] = {}
    st["streak"] = 0
    st["best_streak"] = 0
    plus.save(st)
    return plus.load()


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس %d" % i} for i in range(1, 5)]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس %d" % i} for i in range(1, 3)]},
    ])

    # ---------- مفيش أرقام
    reset()
    text = plus.records_text()
    check("مفيش أرقام بيشرح", "لسه مفيش أرقام" in text, text[:150])
    rec = plus.personal_records()
    check("أطول جلسة صفر", rec["longest"] == 0, rec)
    check("أفضل يوم فاضي", rec["best_day_n"] == 0, rec)

    # ---------- جلسات تركيز
    st = plus.load()
    st["sessions_log"] = [
        {"ts": "2026-12-01T10:00:00", "min": 25, "item": "درس 1"},
        {"ts": "2026-12-02T10:00:00", "min": 50, "item": "درس 2"},
        {"ts": "2026-12-03T10:00:00", "min": 10, "item": "درس 3"},
    ]
    st["minutes_by_day"] = {"2026-12-02": 50, "2026-12-05": 90}
    plus.save(st)

    rec = plus.personal_records()
    check("أطول جلسة ٥٠", rec["longest"] == 50, rec["longest"])
    check("أطول جلسة اسمها", "درس 2" in rec["longest_item"], rec["longest_item"])
    check("أكثر يوم تركيز", rec["focus_day"] == ("2026-12-05", 90), rec["focus_day"])

    text = plus.records_text()
    check("النص فيه أطول جلسة", "أطول جلسة" in text, text[:400])
    check("النص فيه ٥٠", "50" in text, text)
    check("النص فيه أكثر يوم تركيز", "أكثر يوم تركيز" in text, text)
    check("النص فيه ٩٠", "90" in text, text)

    # ---------- إنجاز ملفات في يوم
    for _t in ("درس 1", "درس 2", "درس 3"):
        plus.mark("fiqh", _t)
    rec = plus.personal_records()
    check("أكثر يوم إنجاز ٣", rec["best_day_n"] == 3, rec["best_day_n"])
    check("تاريخ اليوم موجود", len(rec["best_day"]) == 10, rec["best_day"])
    text = plus.records_text()
    check("النص فيه أكثر يوم إنجاز", "أكثر يوم إنجاز" in text, text)
    check("النص فيه ٣ ملف", "3" in text, text)

    # ---------- أفضل امتحان
    plus.add_exam_result("fiqh", 18, 20)
    plus.add_exam_result("alg", 12, 20)
    rec = plus.personal_records()
    check("أفضل امتحان فقه ٩٠٪", rec["best_exam"] and rec["best_exam"][0] == "الفقه",
          rec["best_exam"])
    check("نسبة أفضل امتحان", rec["best_exam"] and int(round(rec["best_exam"][1])) == 90,
          rec["best_exam"])
    text = plus.records_text()
    check("النص فيه أفضل امتحان", "أفضل امتحان" in text, text)
    check("النص فيه 90%", "90%" in text, text)

    # ---------- السلسلة
    st = plus.load()
    st["streak"] = 4
    st["best_streak"] = 11
    plus.save(st)
    text = plus.records_text()
    check("النص فيه أطول سلسلة", "أطول سلسلة" in text and "11" in text, text)

    # ---------- الأمر شغال
    out = plus.handle_command("/records")
    check("الأمر /records بيرد", out is not None and out[0] and "أفضل أرقامك" in out[0],
          (out or [None])[0])
    out_ar = plus.handle_command("/أرقامي")
    check("الأمر بالعربي شغال", out_ar is not None and out_ar[0] and "أفضل أرقامك" in out_ar[0],
          (out_ar or [None])[0])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات أفضل أرقامك ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
