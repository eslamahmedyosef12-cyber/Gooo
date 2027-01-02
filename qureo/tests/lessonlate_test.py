#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /lessonlate (دروس قديمة متراجعتش) + /levelstuck (المستويات الناقصة) — كوريو.

    python tests/lessonlate_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-ll-")
os.environ["DB_PATH"] = str(Path(TMP) / "ll.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 394611


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "يوسف", "تالتة ثانوي", "معهد", "01000000042")
    db.touch_student(U, "يوسف", "يوسف")
    t = plus.today()

    # ---------- ١) مفيش دروس مفتوحة
    check("١ فاضي", plus.lesson_late_rows(U) == [], plus.lesson_late_rows(U))
    txt = plus.lesson_late_text(U)
    check("١ نص", "مفيش دروس قديمة" in txt, txt)

    # ---------- ٢) درس جديد مش محسوب
    db.mark_lesson(U, 1, 1)
    check("٢ مش قديم", plus.lesson_late_rows(U) == [], plus.lesson_late_rows(U))

    # ---------- ٣) درس قديم من غير مراجعة
    plus._exec("UPDATE lesson_progress SET seen_at=? WHERE user_id=? AND level=1 AND lesson=1",
               ((t - dt.timedelta(days=20)).isoformat(), U))
    rows = plus.lesson_late_rows(U)
    check("٣ درس واحد", len(rows) == 1, rows)
    check("٣ العمر", rows[0]["age"] == 20, rows)
    check("٣ المستوى", rows[0]["lv"] == 1, rows)
    check("٣ العنوان", bool(rows[0]["title"]), rows)
    txt = plus.lesson_late_text(U)
    check("٣ نص", "لسه ما راجعتهاش" in txt, txt)
    check("٣ أمر", "/lessonreview 1 1" in txt, txt)

    # ---------- ٤) درس قديم اتراجع مرة → مش محسوب
    db.mark_lesson(U, 1, 2)
    plus._exec("UPDATE lesson_progress SET seen_at=? WHERE user_id=? AND level=1 AND lesson=2",
               ((t - dt.timedelta(days=30)).isoformat(), U))
    plus._exec("INSERT OR REPLACE INTO px_lesson_rev(user_id,level,lesson,last,reps) "
               "VALUES (?,?,?,?,?)", (U, 1, 2, t.isoformat(), 1))
    rows = plus.lesson_late_rows(U)
    check("٤ واحد بس", len(rows) == 1 and rows[0]["lesson"] == 1, rows)

    # ---------- ٥) العتبة بتتغيّر
    check("٥ ٣٠ يوم فاضي", plus.lesson_late_rows(U, 30) == [], plus.lesson_late_rows(U, 30))
    check("٥ ٥ أيام فيه", len(plus.lesson_late_rows(U, 5)) == 1, plus.lesson_late_rows(U, 5))

    # ---------- ٦) المستويات: مستوى فيه دروس مفتوحة
    rows = plus.level_stuck_rows(U)
    check("٦ مستوى واحد", len(rows) == 1 and rows[0]["lv"] == 1, rows)
    lv1 = rows[0]
    check("٦ العدد المفتوح", lv1["opened"] == 2, lv1)
    check("٦ الإجمالي", lv1["total"] >= 2, lv1)
    check("٦ النسبة", 0 < lv1["pct"] <= 100, lv1)
    check("٦ المراجعات", lv1["reviewed"] == 1, lv1)
    txt = plus.level_stuck_text(U)
    check("٦ نص", "مستوياتك الناقصة" in txt, txt)
    check("٦ نص العدد", "فتحت 2 من" in txt, txt)

    # ---------- ٧) مستوى تاني أقل إنجازًا يطلع الأول
    db.mark_lesson(U, 2, 1)
    rows = plus.level_stuck_rows(U)
    check("٧ مستويين", len(rows) == 2, rows)
    check("٧ الأقل الأول", rows[0]["lv"] == 2, rows)
    check("٧ فاضل في الأول", rows[0]["left"] >= 1, rows)

    # ---------- ٨) مفيش دروس خالص
    txt = plus.level_stuck_text(394699)
    check("٨ نص فاضي", "لسه ما فتحتش دروس" in txt, txt)

    # ---------- ٩) الأوامر متسجلة
    names = [c for h in plus.command_handlers() for c in h.commands]
    for c in ("lessonlate", "levelstuck"):
        check("أمر %s متسجل" % c, c in names, names[-6:])
    h = plus.help_lines()
    for c in ("/lessonlate", "/levelstuck"):
        check("الدليل فيه %s" % c, c in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
