#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /topicscsv + /focuscsv في البوت الخاص."""
import csv
import io as _io
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-tc-")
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

    # ---------- 1) ملف المواضيع
    rows = rows_of(plus.topics_csv())
    check("هيدر المواضيع", rows[0] == ["subject", "code", "topic", "confidence", "rated_on"], rows[0])
    check("مفيش مواضيع", len(rows) == 1, rows)

    st = plus.load()
    st["topics"] = {"fiqh": {"الوضوء": {"c": 4, "d": t.isoformat()},
                             "الصلاة": {"c": 2, "d": t.isoformat()}}}
    plus.save(st)

    rows = rows_of(plus.topics_csv())
    check("صفين", len(rows) == 3, rows)
    check("الفقه", rows[1][1] == "fiqh", rows[1])
    check("الثقة رقم", rows[1][3] in ("4", "2"), rows[1])

    # ---------- 2) ملف الجلسات
    rows = rows_of(plus.focus_csv())
    check("هيدر الجلسات", rows[0] == ["date", "minutes"], rows[0])

    st = plus.load()
    st["sessions_log"] = [{"ts": t.isoformat() + "T10:00:00", "min": 25},
                          {"ts": t.isoformat() + "T18:00:00", "min": 40}]
    plus.save(st)

    rows = rows_of(plus.focus_csv())
    check("جلستين", len(rows) == 3, rows)
    check("٢٥ دقيقة", rows[1][1] == "25", rows[1])
    check("٤٠ دقيقة", rows[2][1] == "40", rows[2])

    res = plus.handle_command("/topicscsv")
    check("أمر المواضيع شغال", bool(res and res[2] == "topicscsv"), res)
    res2 = plus.handle_command("/focuscsv")
    check("أمر الجلسات شغال", bool(res2 and res2[2] == "focuscsv"), res2)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات ملف المواضيع والجلسات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
