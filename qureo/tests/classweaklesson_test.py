#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /classweaklesson (أضعف دروس الفصل) + /examcountdown (عدّاد الامتحانات) — كوريو.

    python tests/classweaklesson_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-cwl-")
os.environ["DB_PATH"] = str(Path(TMP) / "cwl.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 380901
U2 = 380902


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    for uid, nm in ((U, "يوسف"), (U2, "زميل")):
        db.register_user(uid, nm, "تالتة ثانوي", "معهد", "0100000000%d" % (uid % 10))
        db.touch_student(uid, nm, nm)
    t = plus.today()

    # ---------- ١) مفيش تمارين
    check("١ فاضي", plus.class_weak_lessons() == [], plus.class_weak_lessons())
    check("١ نص", "مفيش تمارين معلّمة" in plus.class_weak_lessons_text(),
          plus.class_weak_lessons_text())

    # ---------- ٢) تجميع على الفصل
    for uid, lesson, n in ((U, 2, 3), (U2, 2, 1), (U, 1, 1)):
        for ex in range(n):
            plus._exec("INSERT OR REPLACE INTO exercise_marks(user_id, level, lesson, ex_index, mark, ts) "
                       "VALUES (?,?,?,?,?,?)", (uid, 1, lesson, ex, "review", t.isoformat()))
    rows = plus.class_weak_lessons()
    check("٢ صفين", len(rows) == 2, rows)
    top = rows[0] if rows else {}
    check("٢ الدرس الأول", top.get("lesson") == 2, top)
    check("٢ عدد التمارين", top.get("n") == 4, top)
    check("٢ عدد الطلاب", top.get("students") == 2, top)
    txt = plus.class_weak_lessons_text()
    check("٢ نص الطلاب", "2 طالب" in txt, txt)
    check("٢ نص الأمر", "/classweak" in txt, txt)

    # ---------- ٣) العدّاد: مفيش امتحانات
    d = plus.exam_countdown(U)
    check("٣ فاضي", d["exams"] == [], d)
    check("٣ نص", "مفيش امتحانات مسجلة" in plus.exam_countdown_text(U), plus.exam_countdown_text(U))

    # ---------- ٤) امتحان بعد أيام
    plus.set_level_exam(U, 2, (t + dt.timedelta(days=6)).isoformat())
    plus.set_exam_time(U, 2, "09:00")
    plus.set_exam_place(U, 2, "قاعة 2")
    d = plus.exam_countdown(U)
    e = d["exams"][0] if d["exams"] else {}
    check("٤ الأيام", e.get("days") == 6, e)
    check("٤ الوقت", e.get("time") == "09:00", e)
    check("٤ الساعات مش محسوبة", e.get("hours") is None, e)
    txt = plus.exam_countdown_text(U)
    check("٤ نص الأيام", "فاضل 6 يوم" in txt, txt)
    check("٤ نص المكان", "قاعة 2" in txt, txt)

    # ---------- ٥) امتحان النهارده بالساعة
    plus.set_level_exam(U, 3, t.isoformat())
    soon = (dt.datetime.now() + dt.timedelta(hours=3)).strftime("%H:%M")
    plus.set_exam_time(U, 3, soon)
    d = plus.exam_countdown(U)
    check("٥ الأول النهارده", d["exams"] and d["exams"][0]["lv"] == 3, d["exams"])
    e = d["exams"][0] if d["exams"] else {}
    check("٥ الساعات", e.get("hours") is not None and 0 <= e["hours"] <= 3, e)
    txt = plus.exam_countdown_text(U)
    check("٥ نص النهارده", "النهارده" in txt and "ساعة" in txt, txt)

    # ---------- ٦) المراجعات المستحقة على المستوى
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered, seen_at) "
               "VALUES (?,?,?,?,?,?)", (U, 3, 0, 1, 0, t.isoformat()))
    d = plus.exam_countdown(U)
    check("٦ المستحق", d["exams"][0]["left"] == 1, d["exams"][0])
    check("٦ نص المستحق", "لازم يخلص" in plus.exam_countdown_text(U), plus.exam_countdown_text(U))

    # ---------- ٧) الأوامر متسجلة
    names = [c for h in plus.command_handlers() for c in h.commands]
    for c in ("classweaklesson", "examcountdown"):
        check("أمر %s متسجل" % c, c in names, names[-6:])
    h = plus.help_lines()
    check("الدليل فيه examcountdown", "/examcountdown" in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
