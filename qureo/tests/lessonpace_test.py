#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /lessonpace (سرعة فتح الدروس) + /studystreak (سلسلة المذاكرة) — كوريو.

    python tests/lessonpace_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-lp-")
os.environ["DB_PATH"] = str(Path(TMP) / "lp.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 396011


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "يوسف", "تالتة ثانوي", "معهد", "01000000057")
    db.touch_student(U, "يوسف", "يوسف")
    t = plus.today()

    # ---------- ١) مفيش دروس
    check("١ فاضي", plus.lesson_pace_rows(U) == [], plus.lesson_pace_rows(U))
    txt = plus.lesson_pace_text(U)
    check("١ نص", "لسه ما فتحتش دروس" in txt, txt)

    # ---------- ٢) درس واحد = مفيش سرعة
    db.mark_lesson(U, 1, 1)
    rows = plus.lesson_pace_rows(U)
    check("٢ صف واحد", len(rows) == 1, rows)
    check("٢ مفيش متوسط", rows[0]["avg"] is None, rows)
    txt = plus.lesson_pace_text(U)
    check("٢ نص محتاج درسين", "محتاج درسين" in txt, txt)

    # ---------- ٣) تلات دروس بمسافات
    db.mark_lesson(U, 1, 2)
    db.mark_lesson(U, 1, 3)
    for lesson, back in ((1, 8), (2, 5), (3, 1)):
        plus._exec("UPDATE lesson_progress SET seen_at=? WHERE user_id=? AND level=1 AND lesson=?",
                   ((t - dt.timedelta(days=back)).isoformat(), U, lesson))
    rows = plus.lesson_pace_rows(U)
    check("٣ الدروس", rows[0]["n"] == 3, rows)
    check("٣ المتوسط", rows[0]["avg"] == 3.5, rows)
    check("٣ الأسرع", rows[0]["fastest"] == 3, rows)
    check("٣ الأبطأ", rows[0]["slowest"] == 4, rows)
    txt = plus.lesson_pace_text(U)
    check("٣ نص", "كل <b>3.5</b> يوم درس" in txt, txt)
    check("٣ نص الأسرع", "أسرع 3 يوم" in txt, txt)

    # ---------- ٤) مستوى تاني أسرع
    db.mark_lesson(U, 2, 1)
    db.mark_lesson(U, 2, 2)
    plus._exec("UPDATE lesson_progress SET seen_at=? WHERE user_id=? AND level=2 AND lesson=1",
               ((t - dt.timedelta(days=2)).isoformat(), U))
    plus._exec("UPDATE lesson_progress SET seen_at=? WHERE user_id=? AND level=2 AND lesson=2",
               (t.isoformat(), U))
    rows = plus.lesson_pace_rows(U)
    check("٤ مستويين", len(rows) == 2, rows)
    txt = plus.lesson_pace_text(U)
    check("٤ نص أسرع مستوى", "أسرع مستوى عندك" in txt, txt)

    # ---------- ٥) سلسلة المذاكرة: مفيش
    b = plus.study_streak(U, 30)
    check("٥ صفر", b["streak"] == 0 and b["studied"] == 0, b)
    txt = plus.study_streak_text(U, 30)
    check("٥ نص", "مفيش أيام فيها مذاكرة" in txt, txt)

    # ---------- ٦) ٣ أيام ورا بعض
    for i in range(3):
        plus.note_event(U, "study_minutes", "20")
        plus._exec("UPDATE px_events SET ts=? WHERE user_id=? AND kind='study_minutes' "
                   "ORDER BY id DESC LIMIT 1",
                   ((dt.datetime.utcnow() - dt.timedelta(days=i)).strftime("%Y-%m-%d %H:%M:%S"), U))
    b = plus.study_streak(U, 30)
    check("٦ السلسلة", b["streak"] == 3, b)
    check("٦ الأحسن", b["best"] == 3, b)
    check("٦ الأيام", b["studied"] == 3, b)
    check("٦ آخر يوم", b["last"] == t.isoformat(), b)
    txt = plus.study_streak_text(U, 30)
    check("٦ نص", "سلسلتك الحالية: <b>3 يوم</b>" in txt, txt)
    check("٦ نص أحسن", "أحسن سلسلة ليك" in txt, txt)

    # ---------- ٧) السلسلة اتقطعت
    plus._exec("DELETE FROM px_events WHERE user_id=? AND kind='study_minutes'", (U,))
    plus.note_event(U, "study_minutes", "20")
    plus._exec("UPDATE px_events SET ts=? WHERE user_id=? AND kind='study_minutes'",
               ((dt.datetime.utcnow() - dt.timedelta(days=5)).strftime("%Y-%m-%d %H:%M:%S"), U))
    b = plus.study_streak(U, 30)
    check("٧ صفر", b["streak"] == 0, b)
    check("٧ فيه يوم", b["studied"] == 1, b)
    txt = plus.study_streak_text(U, 30)
    check("٧ نص القطع", "السلسلة اتقطعت" in txt, txt)

    # ---------- ٨) الأوامر متسجلة
    names = [c for h in plus.command_handlers() for c in h.commands]
    for c in ("lessonpace", "studystreak"):
        check("أمر %s متسجل" % c, c in names, names[-6:])
    h = plus.help_lines()
    for c in ("/lessonpace", "/studystreak"):
        check("الدليل فيه %s" % c, c in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
