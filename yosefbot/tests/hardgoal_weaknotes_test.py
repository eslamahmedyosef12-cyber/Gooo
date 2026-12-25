#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار هدف الصعب /hardgoal و موادك الضعيفة /weaknotes (البوت الخاص).

    python yosefbot/tests/hardgoal_weaknotes_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-hw2-")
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
    st["items"] = {}
    st["grades"] = {}
    st["notes"] = {}
    st["hard_goal_week"] = 0
    plus.save(st)

    d = dt.date.fromisoformat(plus.today())

    # ---------- هدف الصعب
    text = plus.hard_goal_text()
    check("مفيش هدف", "مفيش هدف متظبط" in text, text[:250])
    check("النص فيه الأمر", "/hardgoal 3" in text, text)

    ok, msg = plus.set_hard_goal("x")
    check("رقم غلط مرفوض", not ok, msg)
    ok, msg = plus.set_hard_goal(0)
    check("صفر مرفوض", not ok, msg)
    ok, msg = plus.set_hard_goal(2)
    check("الهدف اتحدد", ok and plus.load()["hard_goal_week"] == 2, msg)

    st = plus.load()
    st["items"][plus.key("fiqh", "درس 1")] = {"hard": True, "done": plus.today()}
    st["items"][plus.key("alg", "درس 1")] = {"hard": True}
    plus.save(st)

    text = plus.hard_goal_text()
    check("النص فيه التقدم", "1</b> من <b>2" in text, text[:300])
    check("النص فيه فاضل", "فاضل" in text, text)

    st = plus.load()
    st["items"][plus.key("alg", "درس 1")]["done"] = plus.today()
    plus.save(st)
    text = plus.hard_goal_text()
    check("النص بيقول وصلت", "وصلت هدفك" in text, text)

    # ---------- موادك الضعيفة
    rows = plus.weak_notes()
    check("مفيش مواد", rows == [], rows)
    text = plus.weak_notes_text()
    check("النص بيقول تمام", "مفيش مواد تحت" in text, text[:250])

    plus.add_grade("fiqh", "10/20")     # ٥٠٪ — ضعيفة
    plus.add_grade("alg", "18/20")      # ٩٠٪ — كويسة
    st = plus.load()
    st["items"][plus.key("fiqh", "درس 2")] = {"done": plus.today()}
    st["items"][plus.key("fiqh", "درس 3")] = {"done": plus.today()}
    plus.save(st)
    plus.add_note("fiqh", "درس 2", "ملاحظة")

    rows = plus.weak_notes()
    check("مادة واحدة", len(rows) == 1 and rows[0]["sid"] == "fiqh", rows)
    check("متوسطها ٥٠", int(round(rows[0]["avg"])) == 50, rows[0])
    check("٣ ملفات مخلصين", rows[0]["done"] == 3, rows[0])
    check("ملاحظة واحدة", rows[0]["noted"] == 1, rows[0])

    text = plus.weak_notes_text()
    check("النص فيه الفقه", "الفقه" in text, text)
    check("النص فيه التحذير", "من غير ملاحظة" in text, text)
    check("النص فيه الأمر", "/target fiqh" in text, text)

    # ---------- الأوامر
    res = plus.handle_command("/hardgoal")
    check("الأمر /hardgoal شغال", res and res[0] and "هدف الملفات الصعبة" in res[0],
          (res or [None])[0])
    res = plus.handle_command("/weaknotes")
    check("الأمر /weaknotes شغال", res and res[0] and "موادك الضعيفة" in res[0],
          (res or [None])[0])

    hl = plus.help_text()
    for cmd in ("/hardgoal", "/weaknotes"):
        check("الدليل فيه %s" % cmd, cmd in hl, hl[:200])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات هدف الصعب والمواد الضعيفة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
