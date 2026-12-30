#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /journalcsv + /feelscsv في البوت الخاص."""
import csv
import io as _io
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-jc-")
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


def rows_of(blob):
    return list(csv.reader(_io.StringIO(blob.decode("utf-8-sig"))))


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}]},
    ])
    t = plus.now_local().date()

    # ---------- 1) ملف التأملات
    rows = rows_of(plus.journal_csv())
    check("هيدر التأملات", rows[0] == ["week", "reflection"], rows[0])
    check("مفيش تأملات", len(rows) == 1, rows)

    st = plus.load()
    st["journal"] = {"2026-W52": "أسبوع صعب", "2026-W51": "أسبوع كويس"}
    plus.save(st)

    rows = rows_of(plus.journal_csv())
    check("تأملين", len(rows) == 3, rows)
    check("فيه الأسبوع", rows[1][0].startswith("2026-W"), rows[1])
    check("فيه النص", any("أسبوع" in r[1] for r in rows[1:]), rows[1:])

    # ---------- 2) ملف الإحساس
    rows = rows_of(plus.feels_csv())
    check("هيدر الإحساس", rows[0][0] == "subject" and rows[0][-1] == "results", rows[0])
    check("مفيش إحساس", len(rows) == 1, rows)

    st = plus.load()
    st["exam_feel"] = {"fiqh": {"f": "hard", "d": t.isoformat()}}
    st["exam_results"] = {"fiqh": [{"d": t.isoformat(), "s": 16, "m": 20}]}
    plus.save(st)

    rows = rows_of(plus.feels_csv())
    check("صف إحساس", len(rows) == 2, rows)
    check("اسم المادة", rows[1][0] == "الفقه", rows[1])
    check("الإحساس صعب", rows[1][2] == "صعب", rows[1])
    check("المتوسط 80", rows[1][4] == "80", rows[1])
    check("عدد النتايج 1", rows[1][5] == "1", rows[1])

    res = plus.handle_command("/journalcsv")
    check("أمر التأملات شغال", bool(res and res[2] == "journalcsv"), res)
    res2 = plus.handle_command("/feelscsv")
    check("أمر الإحساس شغال", bool(res2 and res2[2] == "feelscsv"), res2)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات ملف التأملات والإحساس ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
