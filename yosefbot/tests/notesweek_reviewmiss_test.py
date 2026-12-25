#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار مراجعة الملاحظات أسبوعيًا /notesweek و إرجاع ملفات الغلط /reviewmiss (البوت الخاص).

    python yosefbot/tests/notesweek_reviewmiss_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-nr-")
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
    st["notes"] = {}
    st["notes_reviewed"] = {}
    st["items"] = {}
    st["misses"] = []
    plus.save(st)

    d = dt.date.fromisoformat(plus.today())

    # ---------- مراجعة الملاحظات
    w = plus.notes_week(7)
    check("مفيش ملاحظات", w["total_notes"] == 0, w)
    text = plus.notes_week_text(7)
    check("النص بيطلب ملاحظة", "/note" in text, text[:200])

    plus.add_note("fiqh", "درس 1", "ملاحظة ١")
    plus.add_note("alg", "درس 1", "ملاحظة ٢")
    plus.add_note("alg", "درس 2", "ملاحظة ٣")

    w = plus.notes_week(7)
    check("٣ ملاحظات", w["total_notes"] == 3, w)
    check("ولا واحدة اتراجعت", w["rows"] == [], w)
    text = plus.notes_week_text(7)
    check("النص فيه راجعت ٠", "راجعت <b>0</b>" in text, text[:300])
    check("النص فيه فاضل", "فاضل" in text, text)

    # راجع واحدة النهارده وواحدة قديمة
    st = plus.load()
    st["notes_reviewed"][plus.key("fiqh", "درس 1")] = plus.today()
    st["notes_reviewed"][plus.key("alg", "درس 1")] = (
        d - dt.timedelta(days=20)).isoformat()
    plus.save(st)

    w = plus.notes_week(7)
    check("واحدة ات راجعت", len(w["rows"]) == 1 and w["rows"][0]["sid"] == "fiqh", w["rows"])
    text = plus.notes_week_text(7)
    check("النص فيه ١ من ٣", "1</b> من <b>3" in text, text[:300])
    check("النص فيه اسم المادة", "الفقه" in text, text)

    # ---------- إرجاع ملفات الغلط
    moved = plus.review_miss()
    check("مفيش ملفات", moved == [], moved)
    text = plus.review_miss_text()
    check("النص بيطلب missfile", "/missfile" in text, text[:250])

    plus.add_miss("fiqh", "غفلة", "درس 1")
    plus.add_miss("alg", "نسيان", "درس 2")
    # درس 1 مخلص، درس 2 مش مخلص
    st = plus.load()
    st["items"][plus.key("fiqh", "درس 1")] = {"done": plus.today()}
    st["items"][plus.key("alg", "درس 2")] = {"next": (d - dt.timedelta(days=2)).isoformat()}
    plus.save(st)

    moved = plus.review_miss()
    check("واحد رجع", len(moved) == 1 and moved[0]["file"] == "درس 1", moved)
    st = plus.load()
    check("next بقت النهارده",
          st["items"][plus.key("fiqh", "درس 1")]["next"] == plus.today(),
          st["items"][plus.key("fiqh", "درس 1")])
    check("غير المخلص ما اتلمسش",
          st["items"][plus.key("alg", "درس 2")]["next"] != plus.today(),
          st["items"][plus.key("alg", "درس 2")])

    text = plus.review_miss_text()
    check("تاني مرة مفيش", "/missfile" in text, text[:250])

    # ---------- الأوامر
    res = plus.handle_command("/notesweek")
    check("الأمر /notesweek شغال", res and res[0] and "مراجعة الملاحظات" in res[0],
          (res or [None])[0])
    res = plus.handle_command("/reviewmiss")
    check("الأمر /reviewmiss شغال", res and res[0] and "ملفات غلطت فيها" in res[0],
          (res or [None])[0])

    hl = plus.help_text()
    for cmd in ("/notesweek", "/reviewmiss"):
        check("الدليل فيه %s" % cmd, cmd in hl, hl[:200])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات مراجعة الملاحظات وإرجاع ملفات الغلط ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
