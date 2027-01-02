#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /noteslast (آخر ملاحظاتك) + /quizgap (أسئلة غلط مش مسجلة) — كوريو.

    python tests/noteslast_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-nls-")
os.environ["DB_PATH"] = str(Path(TMP) / "nls.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 395711


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "يوسف", "تالتة ثانوي", "معهد", "01000000053")
    db.touch_student(U, "يوسف", "يوسف")
    t = plus.today()

    # ---------- ١) مفيش ملاحظات
    check("١ فاضي", plus.notes_last_rows(U) == [], plus.notes_last_rows(U))
    txt = plus.notes_last_text(U)
    check("١ نص", "مفيش ملاحظات لسه" in txt, txt)

    # ---------- ٢) ملاحظة درس
    plus.set_lesson_note(U, 1, 1, "راجع المثال التاني")
    rows = plus.notes_last_rows(U)
    check("٢ صف واحد", len(rows) == 1, rows)
    check("٢ النوع", rows[0]["kind"] == "درس", rows)
    check("٢ النص", rows[0]["note"] == "راجع المثال التاني", rows)
    check("٢ المستوى", rows[0]["lv"] == 1, rows)
    txt = plus.notes_last_text(U)
    check("٢ نص", "آخر ملاحظاتك" in txt, txt)
    check("٢ نص الملاحظة", "راجع المثال التاني" in txt, txt)

    # ---------- ٣) ملاحظة تمرين بعدها = الأحدث الأول
    plus._ensure_ex_notes()
    plus._exec("INSERT OR REPLACE INTO px_ex_notes(user_id, level, lesson, ex_index, note, updated) "
               "VALUES (?,?,?,?,?,?)", (U, 2, 1, 1, "غلطت في الخطوة ٢", "2030-01-01 10:00:00"))
    rows = plus.notes_last_rows(U)
    check("٣ صفين", len(rows) == 2, rows)
    check("٣ الأحدث الأول", rows[0]["kind"] == "تمرين", rows)
    check("٣ الأقدم التاني", rows[1]["kind"] == "درس", rows)

    # ---------- ٤) ملاحظة فاضية مش محسوبة
    plus._exec("INSERT OR REPLACE INTO px_lesson_notes(user_id, level, lesson, note) "
               "VALUES (?,?,?,?)", (U, 3, 1, "   "))
    rows = plus.notes_last_rows(U)
    check("٤ الفاضية مش محسوبة", len(rows) == 2, rows)

    # ---------- ٥) أسئلة غلط مش مسجلة: مفيش إجابات
    check("٥ فاضي", plus.quiz_gap_rows(U) == [], plus.quiz_gap_rows(U))
    txt = plus.quiz_gap_text(U)
    check("٥ نص", "كل غلطة اتسجلت" in txt, txt)

    # ---------- ٦) سؤال غلط مش في الأخطاء
    plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id, level, qidx, correct) "
               "VALUES (?,?,?,?)", (U, 1, 3, 0))
    rows = plus.quiz_gap_rows(U)
    check("٦ سؤال واحد", len(rows) == 1, rows)
    check("٦ المستوى", rows[0]["lv"] == 1, rows)
    check("٦ الرقم", rows[0]["qidx"] == 3, rows)
    txt = plus.quiz_gap_text(U)
    check("٦ نص", "مش داخل في سجل أخطائك" in txt, txt)
    check("٦ نص السؤال", "سؤال 4" in txt, txt)

    # ---------- ٧) لو اتسجل في الأخطاء يطلع من القائمة
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered, seen_at) "
               "VALUES (?,?,?,?,?,?)", (U, 1, 3, 1, 0, t.isoformat()))
    check("٧ اتسجل فمش موجود", plus.quiz_gap_rows(U) == [], plus.quiz_gap_rows(U))

    # ---------- ٨) إجابة صح مش محسوبة
    plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id, level, qidx, correct) "
               "VALUES (?,?,?,?)", (U, 1, 4, 1))
    check("٨ الصح مش محسوب", plus.quiz_gap_rows(U) == [], plus.quiz_gap_rows(U))

    # ---------- ٩) الأوامر متسجلة
    names = [c for h in plus.command_handlers() for c in h.commands]
    for c in ("noteslast", "quizgap"):
        check("أمر %s متسجل" % c, c in names, names[-6:])
    h = plus.help_lines()
    for c in ("/noteslast", "/quizgap"):
        check("الدليل فيه %s" % c, c in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
