#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /levelspan (مدى المستويات) + /notespan (الملاحظات أسبوع بأسبوع) — كوريو.

    python tests/levelspan_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-lsp-")
os.environ["DB_PATH"] = str(Path(TMP) / "lsp.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 395911


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "يوسف", "تالتة ثانوي", "معهد", "01000000056")
    db.touch_student(U, "يوسف", "يوسف")
    t = plus.today()

    # ---------- ١) مفيش مستويات
    check("١ فاضي", plus.level_span_rows(U) == [], plus.level_span_rows(U))
    txt = plus.level_span_text(U)
    check("١ نص", "لسه ما فتحتش دروس" in txt, txt)

    # ---------- ٢) مستوى فيه درسين على أيام
    db.mark_lesson(U, 1, 1)
    db.mark_lesson(U, 1, 2)
    plus._exec("UPDATE lesson_progress SET seen_at=? WHERE user_id=? AND level=1 AND lesson=1",
               ((t - dt.timedelta(days=9)).isoformat(), U))
    plus._exec("UPDATE lesson_progress SET seen_at=? WHERE user_id=? AND level=1 AND lesson=2",
               (t.isoformat(), U))
    rows = plus.level_span_rows(U)
    check("٢ صف واحد", len(rows) == 1, rows)
    check("٢ المستوى", rows[0]["lv"] == 1, rows)
    check("٢ الدروس", rows[0]["n"] == 2, rows)
    check("٢ المدة", rows[0]["days"] == 9, rows)
    check("٢ أول يوم", rows[0]["first"] == (t - dt.timedelta(days=9)).isoformat(), rows)
    txt = plus.level_span_text(U)
    check("٢ نص", "مدى مستوياتك" in txt, txt)
    check("٢ نص المدة", "9 يوم" in txt, txt)

    # ---------- ٣) مستوى تاني أسرع
    db.mark_lesson(U, 2, 1)
    plus._exec("UPDATE lesson_progress SET seen_at=? WHERE user_id=? AND level=2",
               ((t - dt.timedelta(days=1)).isoformat(), U))
    rows = plus.level_span_rows(U)
    check("٣ مستويين", len(rows) == 2, rows)
    txt = plus.level_span_text(U)
    check("٣ نص الأسرع", "أسرع مستوى" in txt, txt)
    check("٣ نص الأطول", "أطول مستوى" in txt, txt)

    # ---------- ٤) ملاحظات أسبوع بأسبوع: مفيش
    rows = plus.note_span_rows(U)
    check("٤ صفوف", len(rows) >= 1, rows)
    check("٤ كله صفر", sum(r["n"] for r in rows) == 0, rows)
    txt = plus.note_span_text(U)
    check("٤ نص", "لسه ما كتبتش ملاحظات" in txt, txt)

    # ---------- ٥) ملاحظات النهارده
    plus.set_lesson_note(U, 1, 1, "راجع المثال")
    plus.set_lesson_note(U, 1, 2, "الفرق بين الحالتين")
    rows = plus.note_span_rows(U)
    cur = rows[0]
    check("٥ الأسبوع الحالي", cur["w"] == "%04d-W%02d" % (t.isocalendar()[0], t.isocalendar()[1]),
          rows)
    check("٥ العدد", cur["n"] == 2, rows)
    txt = plus.note_span_text(U)
    check("٥ نص", "ملاحظاتك أسبوع بأسبوع" in txt, txt)
    check("٥ نص العدد", "<b>2</b> ملاحظة" in txt, txt)
    check("٥ نص الأكتر", "أكتر أسبوع" in txt, txt)

    # ---------- ٦) ملاحظة تمرين بتحسب
    plus._ensure_ex_notes()
    plus._exec("INSERT OR REPLACE INTO px_ex_notes(user_id, level, lesson, ex_index, note) "
               "VALUES (?,?,?,?,?)", (U, 1, 1, 1, "غلطة في الخطوة"))
    rows = plus.note_span_rows(U)
    check("٦ بقت ٣", rows[0]["n"] == 3, rows)

    # ---------- ٧) الأوامر متسجلة
    names = [c for h in plus.command_handlers() for c in h.commands]
    for c in ("levelspan", "notespan"):
        check("أمر %s متسجل" % c, c in names, names[-6:])
    h = plus.help_lines()
    for c in ("/levelspan", "/notespan"):
        check("الدليل فيه %s" % c, c in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
