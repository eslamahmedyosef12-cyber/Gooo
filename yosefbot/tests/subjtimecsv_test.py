#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /subjtimecsv (ملف وقت المواد) + /gradevsminutes (الوقت مقابل الدرجات)."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-csv-")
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

    # ---------- ١) ملف فاضي
    csv = plus.subj_time_csv(plus.load())
    lines = [x for x in csv.split("\n") if x.strip()]
    check("هيدر بس", len(lines) == 1, csv)
    check("الهيدر صح", "اليوم" in lines[0] and "المادة" in lines[0] and "الدقايق" in lines[0],
          lines[0])
    check("اسم الملف", plus.subj_time_csv_name().startswith("yosef-subjtime-"),
          plus.subj_time_csv_name())

    # ---------- ٢) ملف ببيانات
    plus.subj_time_add("fiqh", 40, plus.load())
    plus.subj_time_add("alg", 25, plus.load())
    csv = plus.subj_time_csv(plus.load())
    lines = [x for x in csv.split("\n") if x.strip()]
    check("٣ سطور", len(lines) == 3, csv)
    check("فيه الفقه", "الفقه" in csv, csv)
    check("فيه الجبر", "الجبر" in csv, csv)
    check("فيه ٤٠", ",40" in csv, csv)
    check("فيه ٢٥", ",25" in csv, csv)
    check("BOM موجود", csv.startswith("\ufeff"), csv[:5])

    # ---------- ٣) الوقت مقابل الدرجات
    txt = plus.subj_time_grade_text(plus.load())
    check("النص فيه مفيش درجات", "مفيش درجات" in txt, txt[:400])

    st = plus.load()
    st["grades"] = {
        "fiqh": [{"s": 19, "m": 20, "w": 0, "t": "أ", "d": t.isoformat()}],
        "alg": [{"s": 11, "m": 20, "w": 0, "t": "ج", "d": t.isoformat()}],
    }
    plus.save(st)

    rows = plus.subj_time_grade_rows(plus.load())
    check("مادتين", len(rows) == 2, rows)
    fiqh = [r for r in rows if r["sid"] == "fiqh"][0]
    check("الفقه ٤٠ دقيقة", fiqh["min"] == 40, fiqh)
    check("الفقه ٩٥٪", fiqh["avg"] == 95.0, fiqh)
    check("الترتيب بالوقت", rows[0]["sid"] == "fiqh", rows)

    txt = plus.subj_time_grade_text(plus.load())
    check("النص فيه النسب", "95" in txt and "55" in txt, txt[:500])
    check("النص فيه وقت/درجة", "وقتك رايح أكتر" in txt or "أكتر مادة" in txt, txt[:600])

    # ---------- ٤) الأمر بيرجّع مفتاح الملف
    res = plus.handle_command("/subjtimecsv")
    check("أمر الملف شغال", bool(res and res[2] == "subjtimecsv"), res)
    res2 = plus.handle_command("/gradevsminutes")
    check("أمر الوقت والدرجات شغال", bool(res2 and res2[0]), res2)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات ملف وقت المواد والوقت مقابل الدرجات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
