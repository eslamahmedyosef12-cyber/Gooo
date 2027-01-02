#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /dayclose (قفل اليوم) + /parentgrade (نص للأهل عن الدرجات) — كوريو.

    python tests/dayclose_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-dc-")
os.environ["DB_PATH"] = str(Path(TMP) / "dc.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 395011


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "يوسف", "تالتة ثانوي", "معهد", "01000000046")
    db.touch_student(U, "يوسف", "يوسف")
    t = plus.today()

    # ---------- ١) يوم فاضي
    b = plus.day_close(U)
    check("١ صفر", b["minutes"] == 0 and b["lessons"] == 0 and b["mistakes"] == 0, b)
    txt = plus.day_close_text(U)
    check("١ نص", "مفيهوش أي تسجيل" in txt, txt)
    check("١ أمر", "/plannow" in txt, txt)

    # ---------- ٢) يوم فيه شغل
    plus.note_event(U, "study_minutes", "35")
    db.mark_lesson(U, 1, 1)
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered, seen_at) "
               "VALUES (?,?,?,?,?,?)", (U, 1, 0, 1, 0, t.isoformat()))
    b = plus.day_close(U)
    check("٢ الدقايق", b["minutes"] == 35, b)
    check("٢ الدروس", b["lessons"] == 1, b)
    check("٢ الأخطاء", b["mistakes"] == 1, b)
    txt = plus.day_close_text(U)
    check("٢ نص الدقايق", "<b>35 دقيقة</b>" in txt, txt)
    check("٢ نص الدروس", "فتحت <b>1</b> درس" in txt, txt)
    check("٢ نص الأخطاء", "سجلت <b>1</b> غلطة" in txt, txt)

    # ---------- ٣) مفيش دروس مستحقة بكرة
    txt = plus.day_close_text(U)
    check("٣ نص مفيش مستحق", "مفيش دروس مستحقة بكرة" in txt, txt)

    # ---------- ٤) درس قديم مستحق
    plus._exec("UPDATE lesson_progress SET seen_at=? WHERE user_id=? AND level=1 AND lesson=1",
               ((t - dt.timedelta(days=9)).isoformat(), U))
    b = plus.day_close(U)
    check("٤ فيه مستحق", len(b["next"]) >= 1, b)
    txt = plus.day_close_text(U)
    check("٤ نص المستحق", "أول حاجة بكرة" in txt, txt)

    # ---------- ٥) امتحان بكرة
    plus.set_exam_date(U, (t + dt.timedelta(days=1)).isoformat())
    txt = plus.day_close_text(U)
    check("٥ نص الامتحان", "امتحانك قريب" in txt, txt)

    # ---------- ٦) نص الأهل: مفيش امتحانات
    txt = plus.parent_grade_text(U)
    check("٦ نص فاضي", "لسه مفيش امتحانات مستوى" in txt, txt)

    # ---------- ٧) نص الأهل بنتايج
    plus._exec("INSERT OR REPLACE INTO px_realexam(user_id, level, score, total, ts) "
               "VALUES (?,?,?,?,?)", (U, 1, 15, 20, "2027-01-01 10:00:00"))
    plus._exec("INSERT OR REPLACE INTO px_realexam(user_id, level, score, total, ts) "
               "VALUES (?,?,?,?,?)", (U, 2, 17, 20, "2027-01-02 10:00:00"))
    txt = plus.parent_grade_text(U)
    check("٧ العنوان", "نص للأهل عن الدرجات" in txt, txt)
    check("٧ المستوى", "مستوى 2: 17 من 20 (85%)" in txt, txt)
    check("٧ الأعلى", "أعلى نتيجة: <b>85%</b>" in txt, txt)
    check("٧ آخر نتيجة", "آخر نتيجة: <b>85%</b>" in txt, txt)
    check("٧ الفرق", "أحسن من اللي قبله" in txt, txt)

    # ---------- ٨) النتيجة نزلت
    plus._exec("INSERT OR REPLACE INTO px_realexam(user_id, level, score, total, ts) "
               "VALUES (?,?,?,?,?)", (U, 3, 10, 20, "2027-01-03 10:00:00"))
    txt = plus.parent_grade_text(U)
    check("٨ آخر أقل", "آخر امتحان أقل من اللي قبله" in txt, txt)
    check("٨ النسبة", "(50%)" in txt, txt)

    # ---------- ٩) الأوامر متسجلة
    names = [c for h in plus.command_handlers() for c in h.commands]
    for c in ("dayclose", "parentgrade"):
        check("أمر %s متسجل" % c, c in names, names[-6:])
    h = plus.help_lines()
    for c in ("/dayclose", "/parentgrade"):
        check("الدليل فيه %s" % c, c in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
