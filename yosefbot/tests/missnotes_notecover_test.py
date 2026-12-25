#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار ملفات الغلط من غير ملاحظة /missnotes و تغطية الملاحظات /notecover (البوت الخاص).

    python yosefbot/tests/missnotes_notecover_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-nn-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس %d" % i} for i in range(1, 4)]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس %d" % i} for i in range(1, 3)]},
    ])
    st = plus.load()
    st["misses"] = []
    st["items"] = {}
    st["notes"] = {}
    plus.save(st)

    # ---------- ملفات الغلط من غير ملاحظة
    check("مفيش حاجة", plus.miss_notes_gap() == [], plus.miss_notes_gap())
    text = plus.miss_notes_text()
    check("النص بيقول تمام", "كل ملف غلطت فيه ليه ملاحظة" in text, text[:200])

    plus.add_miss("fiqh", "غفلة", "درس 1")
    plus.add_miss("fiqh", "غفلة", "درس 1")
    plus.add_miss("fiqh", "مش فاهم", "درس 2")
    plus.add_miss("alg", "نسيان", "درس 1")

    rows = plus.miss_notes_gap()
    check("٣ ملفات", len(rows) == 3, rows)
    check("الأكتر غلطات الأول", rows[0]["file"] == "درس 1" and rows[0]["n"] == 2, rows[0])
    check("فيه اسم المادة", rows[0]["name"] == "الفقه", rows[0])

    text = plus.miss_notes_text()
    check("النص فيه الملف", "درس 1" in text, text)
    check("النص فيه الأمر", "/note fiqh" in text, text)

    # بعد كتابة ملاحظة
    plus.add_note("fiqh", "درس 1", "المعادلة مهمة")
    rows = plus.miss_notes_gap()
    check("بقوا ٢", len(rows) == 2, rows)
    check("درس 1 اتشال", all(r["file"] != "درس 1" or r["sid"] != "fiqh" for r in rows), rows)

    # ---------- تغطية الملاحظات
    check("مفيش ملفات خلصت", plus.note_coverage() == [], plus.note_coverage())
    text = plus.note_cover_text()
    check("النص بيطلب خطة", "/plan" in text, text[:200])

    st = plus.load()
    st["items"][plus.key("fiqh", "درس 1")] = {"done": plus.today()}
    st["items"][plus.key("fiqh", "درس 2")] = {"done": plus.today()}
    st["items"][plus.key("alg", "درس 1")] = {"done": plus.today()}
    plus.save(st)
    plus.add_note("fiqh", "درس 1", "ملاحظة")

    rows = plus.note_coverage()
    check("مادتين", len(rows) == 2, rows)
    by = {r["sid"]: r for r in rows}
    check("الفقه ٥٠٪", by["fiqh"]["pct"] == 50 and by["fiqh"]["done"] == 2, by["fiqh"])
    check("الجبر ٠٪", by["alg"]["pct"] == 0, by["alg"])
    check("الأسوأ الأول", rows[0]["sid"] == "alg", rows)

    text = plus.note_cover_text()
    check("النص فيه النسبة", "%" in text, text[:300])
    check("النص فيه أقل مادة", "أقل مادة" in text, text)

    # ---------- الأوامر
    res = plus.handle_command("/missnotes")
    check("الأمر /missnotes شغال", res and res[0] and "من غير ملاحظة" in res[0],
          (res or [None])[0])
    res = plus.handle_command("/notecover")
    check("الأمر /notecover شغال", res and res[0] and "تغطية الملاحظات" in res[0],
          (res or [None])[0])

    hl = plus.help_text()
    for cmd in ("/missnotes", "/notecover"):
        check("الدليل فيه %s" % cmd, cmd in hl, hl[:200])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات ملاحظات الغلطات وتغطية الملاحظات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
