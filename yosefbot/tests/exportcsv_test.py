#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /sleepcsv + /targetscsv في البوت الخاص."""
import csv
import datetime as dt
import io as _io
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-ex-")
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

    # ---------- 1) ملف النوم
    rows = rows_of(plus.sleep_csv())
    check("هيدر النوم", rows[0] == ["date", "hours", "goal"], rows[0])

    st = plus.load()
    st["sleep"] = {(t - dt.timedelta(days=i)).isoformat(): 7.0 + (i % 2)
                   for i in range(3)}
    st["sleep_goal"] = 8.0
    plus.save(st)

    rows = rows_of(plus.sleep_csv())
    check("٣ صفوف", len(rows) == 4, rows)
    check("فيه الهدف", rows[1][2] in ("8", "8.0"), rows[1])
    check("الساعات رقم", float(rows[1][1]) >= 7.0, rows[1])

    # ---------- 2) ملف الأهداف
    rows = rows_of(plus.targets_csv())
    check("هيدر الأهداف", rows[0][0] == "subject" and rows[0][-1] == "state", rows[0])
    check("مفيش أهداف", len(rows) == 1, rows)

    st = plus.load()
    st["targets"] = {"fiqh": 90, "alg": 70}
    st["grades"] = {
        "fiqh": [{"s": 16, "m": 20, "w": 0, "t": "أ", "d": t.isoformat()}],
        "alg": [{"s": 18, "m": 20, "w": 0, "t": "ب", "d": t.isoformat()}],
    }
    plus.save(st)

    rows = rows_of(plus.targets_csv())
    check("صفين أهداف", len(rows) == 3, rows)
    by = {r[1]: r for r in rows[1:]}
    check("الفقه تحت الهدف", by["fiqh"][-1] == "below", by.get("fiqh"))
    check("الجبر فوق الهدف", by["alg"][-1] == "above", by.get("alg"))
    check("الفقه ناقص ١٠", by["fiqh"][4] == "-10", by.get("fiqh"))

    res = plus.handle_command("/sleepcsv")
    check("أمر النوم شغال", bool(res and res[2] == "sleepcsv"), res)
    res2 = plus.handle_command("/targetscsv")
    check("أمر الأهداف شغال", bool(res2 and res2[2] == "targetscsv"), res2)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات ملفات النوم والأهداف ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
