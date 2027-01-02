#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /noteless (دروس من غير ملاحظة) + /srsmix (بطاقاتك على المستويات) — كوريو.

    python tests/noteless_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-nl-")
os.environ["DB_PATH"] = str(Path(TMP) / "nl.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 395111


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "يوسف", "تالتة ثانوي", "معهد", "01000000047")
    db.touch_student(U, "يوسف", "يوسف")
    t = plus.today()

    # ---------- ١) مفيش دروس مفتوحة
    check("١ فاضي", plus.lesson_note_gap(U) == [], plus.lesson_note_gap(U))
    txt = plus.lesson_note_gap_text(U)
    check("١ نص", "كل الدروس اللي فتحتها عليها ملاحظات" in txt, txt)

    # ---------- ٢) درسين مفتوحين من غير ملاحظة
    db.mark_lesson(U, 1, 1)
    db.mark_lesson(U, 1, 2)
    rows = plus.lesson_note_gap(U)
    check("٢ درسين", len(rows) == 2, rows)
    check("٢ الأول", rows[0]["lesson"] == 1, rows)
    check("٢ العنوان", bool(rows[0]["title"]), rows)
    txt = plus.lesson_note_gap_text(U)
    check("٢ نص العدد", "منهم <b>2</b> من غير ملاحظة" in txt, txt)
    check("٢ أمر", "/lessonnote 1 1" in txt, txt)

    # ---------- ٣) ملاحظة على درس
    ok, _msg = plus.set_lesson_note(U, 1, 1, "راجع المثال التاني")
    check("٣ الملاحظة اتسجلت", ok is True, _msg)
    rows = plus.lesson_note_gap(U)
    check("٣ فاضل واحد", len(rows) == 1 and rows[0]["lesson"] == 2, rows)
    txt = plus.lesson_note_gap_text(U)
    check("٣ نص فاضل", "منهم <b>1</b> من غير ملاحظة" in txt, txt)

    # ---------- ٤) كل الدروس عليها ملاحظات
    plus.set_lesson_note(U, 1, 2, "الفرق بين الحالتين")
    check("٤ مفيش فاضي", plus.lesson_note_gap(U) == [], plus.lesson_note_gap(U))
    txt = plus.lesson_note_gap_text(U)
    check("٤ نص تمام", "كل الدروس اللي فتحتها عليها ملاحظات" in txt, txt)

    # ---------- ٥) بطاقات: مفيش
    check("٥ فاضي", plus.srs_mix_rows(U) == [], plus.srs_mix_rows(U))
    txt = plus.srs_mix_text(U)
    check("٥ نص", "مفيش بطاقات لسه" in txt, txt)

    # ---------- ٦) بطاقات على مستويين
    for q in range(3):
        due = t.isoformat() if q < 2 else (t + dt.timedelta(days=4)).isoformat()
        plus._exec("INSERT OR REPLACE INTO px_srs(user_id, level, qidx, due, reps) "
                   "VALUES (?,?,?,?,?)", (U, 1, q, due, 1 if q else 0))
    plus._exec("INSERT OR REPLACE INTO px_srs(user_id, level, qidx, due, reps) "
               "VALUES (?,?,?,?,?)", (U, 2, 0, t.isoformat(), 1))
    rows = plus.srs_mix_rows(U)
    check("٦ مستويين", len(rows) == 2, rows)
    check("٦ الأول الأكتر مستحق", rows[0]["lv"] == 1 and rows[0]["due"] == 2, rows)
    check("٦ إجمالي المستوى", rows[0]["n"] == 3, rows)
    check("٦ المتمرن", rows[0]["practiced"] == 2, rows)
    check("٦ التاني", rows[1]["lv"] == 2 and rows[1]["due"] == 1, rows)
    txt = plus.srs_mix_text(U)
    check("٦ نص الإجمالي", "عندك <b>4</b> بطاقة" in txt, txt)
    check("٦ نص مستحق", "مستحق منهم <b>3</b>" in txt, txt)
    check("٦ نص البدء", "ابدأ بـ" in txt, txt)

    # ---------- ٧) مفيش مستحق
    plus._exec("UPDATE px_srs SET due=? WHERE user_id=?",
               ((t + dt.timedelta(days=9)).isoformat(), U))
    rows = plus.srs_mix_rows(U)
    check("٧ مفيش مستحق", all(r["due"] == 0 for r in rows), rows)
    txt = plus.srs_mix_text(U)
    check("٧ نص مستحق", "مفيش مستحق النهارده" in txt, txt)

    # ---------- ٨) الأوامر متسجلة
    names = [c for h in plus.command_handlers() for c in h.commands]
    for c in ("noteless", "srsmix"):
        check("أمر %s متسجل" % c, c in names, names[-6:])
    h = plus.help_lines()
    for c in ("/noteless", "/srsmix"):
        check("الدليل فيه %s" % c, c in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
