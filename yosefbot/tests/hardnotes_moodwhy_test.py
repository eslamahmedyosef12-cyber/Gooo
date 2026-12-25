#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار صعب من غير ملاحظة /hardnotes و سبب طاقتي /moodwhy (البوت الخاص).

    python yosefbot/tests/hardnotes_moodwhy_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-hm-")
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
    st["notes"] = {}
    st["mood"] = {}
    st["mood_why"] = {}
    plus.save(st)

    # ---------- صعب من غير ملاحظة
    check("مفيش حاجة", plus.hard_notes_gap() == [], plus.hard_notes_gap())
    text = plus.hard_notes_text()
    check("النص بيقول تمام", "كل ملف صعب ليه ملاحظة" in text, text[:200])

    st = plus.load()
    st["items"][plus.key("fiqh", "درس 1")] = {"hard": True, "done": plus.today()}
    st["items"][plus.key("alg", "درس 2")] = {"hard": True}
    st["items"][plus.key("fiqh", "درس 2")] = {"hard": True}
    plus.save(st)
    plus.add_note("fiqh", "درس 2", "ملاحظة موجودة")

    rows = plus.hard_notes_gap()
    check("٢ من غير ملاحظة", len(rows) == 2, rows)
    check("المخلص الأول", rows[0]["file"] == "درس 1" and rows[0]["done"] is True, rows[0])
    check("غير المخلص التاني", rows[1]["file"] == "درس 2" and rows[1]["done"] is False, rows[1])
    check("اللي عليه ملاحظة مش موجود", all(r["file"] != "درس 2" or r["sid"] != "fiqh"
                                          for r in rows), rows)

    text = plus.hard_notes_text()
    check("النص فيه العدد", "2" in text, text[:300])
    check("النص فيه الأمر", "/note" in text, text)
    check("النص فيه لسه ما خلصش", "لسه ما خلصش" in text, text)

    # ---------- سبب طاقتي
    rows = plus.mood_why_rows()
    check("مفيش أسباب", rows == [], rows)
    text = plus.mood_why_text()
    check("النص بيطلب سبب", "/moodwhy" in text, text[:200])

    ok, msg = plus.set_mood_why("")
    check("سبب فاضي مرفوض", not ok, msg)

    ok, msg = plus.set_mood_why("مش نايم كفاية")
    check("اتسجل السبب", ok and "مش نايم كفاية" in msg, msg)
    plus.set_mood(2)

    rows = plus.mood_why_rows()
    check("سبب واحد", len(rows) == 1, rows)
    check("مربوط بالطاقة", rows[0]["mood"] == 2, rows[0])

    text = plus.mood_why_text()
    check("النص فيه السبب", "مش نايم كفاية" in text, text[:300])
    check("النص فيه الطاقة", "طاقة" in text, text)
    check("النص فيه أسوأ سبب", "طاقة واطية" in text, text)

    # سبب قديم مش بيتحسب
    st = plus.load()
    old = (dt.date.fromisoformat(plus.today()) - dt.timedelta(days=45)).isoformat()
    st["mood_why"][old] = "سبب قديم"
    plus.save(st)
    rows = plus.mood_why_rows(30)
    check("القديم برّه", all(r["why"] != "سبب قديم" for r in rows), rows)

    # ---------- الأوامر
    res = plus.handle_command("/hardnotes")
    check("الأمر /hardnotes شغال", res and res[0] and "صعب من غير ملاحظة" in res[0],
          (res or [None])[0])
    res = plus.handle_command("/moodwhy نايم كويس")
    check("الأمر /moodwhy بيسجل", res and res[0] and "نايم كويس" in res[0],
          (res or [None])[0])

    hl = plus.help_text()
    for cmd in ("/hardnotes", "/moodwhy"):
        check("الدليل فيه %s" % cmd, cmd in hl, hl[:200])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الصعب من غير ملاحظة وسبب الطاقة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
