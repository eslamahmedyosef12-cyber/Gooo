#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /kitreset + /doubtscsv في البوت الخاص."""
import csv
import io as _io
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-kr-")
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

    # ---------- 1) رجّع الشنطة
    plus.kit_add("شيء غريب")
    items = plus.kit_items(plus.load())
    check("الشيء اتضاف", any(it["t"] == "شيء غريب" for it in items), items[-1:])

    msg = plus.kit_reset()
    check("اتعمل الريسِت", isinstance(msg, str) and "افتراضية" in msg, msg)
    items = plus.kit_items(plus.load())
    check("الشيء اتشال", not any(it["t"] == "شيء غريب" for it in items), items)
    check("عدد العناصر الافتراضي", len(items) == len(plus.KIT_DEFAULT), len(items))
    check("كله مش متعلّم", all(not it["done"] for it in items), items[:3])

    # ---------- 2) أسئلتك كملف
    st = plus.load()
    st["doubts"] = [
        {"d": t.isoformat(), "sid": "fiqh", "q": "إزاي أحسب نصيب الأم؟", "done": ""},
        {"d": t.isoformat(), "sid": "alg", "q": "إمتى أستخدم القانون؟",
         "done": t.isoformat()},
    ]
    plus.save(st)

    blob = plus.doubts_csv()
    rows = list(csv.reader(_io.StringIO(blob.decode("utf-8-sig"))))
    check("هيدر", rows[0][0] == "subject" and rows[0][-1] == "status", rows[0])
    check("صفين", len(rows) == 3, rows)
    check("الفقه موجود", rows[1][1] == "fiqh", rows[1])
    check("السؤال موجود", "نصيب الأم" in rows[1][2], rows[1])
    check("مفتوح", rows[1][5] == "open", rows[1])
    check("مقفول", rows[2][5] == "closed", rows[2])

    res = plus.handle_command("/kitreset")
    check("أمر الريسِت شغال", bool(res and res[0]), res)
    res2 = plus.handle_command("/doubtscsv")
    check("أمر الملف شغال", bool(res2 and res2[2] == "doubts"), res2)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات رجوع الشنطة وملف الأسئلة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
