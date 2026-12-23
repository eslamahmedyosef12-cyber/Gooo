#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار تصدير الدرجات وآخر اللي اشتغلت عليه (البوت الخاص).

    python yosefbot/tests/gradescsv_recent_test.py
"""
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس ١"}, {"t": "درس ٢"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس ١"}]},
    ])

    # تصدير الدرجات
    empty = plus.grades_csv()
    check("CSV فاضي فيه الهيدر", b"subject,label,score,max" in empty, empty[:60])
    plus.add_grade("fiqh", "18/20", "الشفوي")
    plus.add_grade("alg", "9/10", "واجب")
    csv_bytes = plus.grades_csv()
    text = csv_bytes.decode("utf-8-sig")
    check("CSV فيه المادتين", "الفقه" in text and "الجبر" in text, text[:200])
    check("CSV فيه الدرجات", "18" in text and "90" in text, text)
    check("CSV فيه صفين", len([l for l in text.splitlines() if l.strip()]) == 3,
          len(text.splitlines()))
    check("CSV بيفتح في إكسل (BOM)", csv_bytes.startswith(b"\xef\xbb\xbf"), csv_bytes[:4])

    res = plus.handle_command("/gradescsv")
    check("أمر /gradescsv", res is not None and res[2] == "grades", res[2] if res else None)
    res = plus.handle_callback("p:gradescsv")
    check("زر درجاتي CSV", res is not None and res[2] == "grades", res[2] if res else None)

    # آخر اللي اشتغلت عليه
    check("قائمة فاضية", "لسه مفيش" in plus.recent_text())
    plus.mark("fiqh", "درس ١")
    plus.mark("alg", "درس ١")
    rows = plus.recent_rows()
    check("عنصرين في القائمة", len(rows) == 2, len(rows))
    check("النوع done", all(r[1] == "done" for r in rows), rows)
    text = plus.recent_text()
    check("النص فيه المواد", "الفقه" in text and "الجبر" in text, text[:160])
    check("النص فيه التاريخ", "-" in text, text[:80])
    plus.mark("fiqh", "درس ١", done=False)
    rows = plus.recent_rows()
    check("اللي اترجّع خرج من القائمة", all(r[3] != "درس ١" or r[2] != "fiqh" for r in rows), rows)

    res = plus.handle_command("/recent")
    check("أمر /recent", res is not None and "آخر" in res[0], res[0][:40] if res else None)
    res = plus.handle_callback("p:recent")
    check("زر آخر اللي اشتغلت عليه", res is not None and "آخر" in res[0], res[0][:40] if res else None)
    datas = [b["callback_data"] for row in plus.menu_rows() for b in row]
    check("القائمة فيها آخر اللي اشتغلت عليه", "p:recent" in datas, datas)
    check("القائمة فيها درجاتي CSV", "p:gradescsv" in datas, datas)

    print("\n%d فشل" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
