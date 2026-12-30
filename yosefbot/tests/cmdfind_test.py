#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /cmdfind + /kitcsv في البوت الخاص."""
import csv
import io as _io
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-cf-")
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
    plus.update_sections([{"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}]}])

    # ---------- 1) البحث في الأوامر
    rows = plus.cmd_search("امتحان")
    check("فيه نتايج", len(rows) > 0, len(rows))
    check("كله أوامر", all(c.startswith("/") for c, _d in rows), rows[:3])
    check("مفيش تكرار", len(rows) == len(set(c for c, _d in rows)), rows)

    by_code = plus.cmd_search("grade")
    check("بحث بالكود", any("grade" in c for c, _d in by_code), by_code[:3])

    txt = plus.cmd_search_text("امتحان")
    check("النص فيه نتايج", "نتايج البحث" in txt, txt[:200])
    check("النص فيه مفيش للغريب", "مفيش أمر" in plus.cmd_search_text("zzzzz"),
          plus.cmd_search_text("zzzzz")[:120])
    check("من غير كلمة بيشرح", "/cmdfind" in plus.cmd_search_text(""),
          plus.cmd_search_text("")[:120])

    # ---------- 2) ملف الشنطة
    rows = rows_of(plus.kit_csv())
    check("هيدر الشنطة", rows[0] == ["item", "done"], rows[0])
    check("فيه عناصر", len(rows) > 1, len(rows))

    plus.kit_done_all()
    rows = rows_of(plus.kit_csv())
    check("بقى كله جاهز", all(r[1] == "1" for r in rows[1:]), rows[1:3])

    res = plus.handle_command("/cmdfind امتحان")
    check("أمر البحث شغال", bool(res and res[0]), res)
    res2 = plus.handle_command("/kitcsv")
    check("أمر الملف شغال", bool(res2 and res2[2] == "kitcsv"), res2)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات البحث في الأوامر وملف الشنطة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
