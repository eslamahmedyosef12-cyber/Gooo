#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /classweekrecap (أسبوع الفصل) + /examlist (خط الامتحانات) — كوريو.

    python tests/classweekrecap_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-cwr-")
os.environ["DB_PATH"] = str(Path(TMP) / "cwr.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 384201
U2 = 384202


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
        db.register_user(uid, nm, "تالتة ثانوي", "معهد", "0100000001%d" % (uid % 10))
        db.touch_student(uid, nm, nm)
    t = plus.today()

    # ---------- ١) أسبوع فاضي
    d = plus.class_week_recap()
    check("١ صفر", d["lessons"] == 0 and d["answers"] == 0, d)
    txt = plus.class_week_recap_text()
    check("١ نص", "أسبوع الفصل" in txt, txt)
    check("١ نص هادي", "أسبوع هادي" in txt, txt)

    # ---------- ٢) نشاط الفصل
    plus.db.mark_lesson(U, 1, 1)
    plus.db.mark_lesson(U2, 1, 1)
    plus.db.mark_lesson(U2, 1, 2)
    plus._exec("UPDATE lesson_progress SET seen_at=?", (t.isoformat(),))
    plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id, level, qidx, correct, answered_at) "
               "VALUES (?,?,?,?,?)", (U, 1, 30, 1, t.isoformat() + " 09:00:00"))
    plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id, level, qidx, correct, answered_at) "
               "VALUES (?,?,?,?,?)", (U2, 1, 31, 0, t.isoformat() + " 09:05:00"))
    d = plus.class_week_recap()
    check("٢ الدروس", d["lessons"] == 3, d)
    check("٢ الطلاب", d["students"] == 2, d)
    check("٢ الإجابات", d["answers"] == 2, d)
    check("٢ الدقة", d["acc"] == 50, d)
    check("٢ الحلّالين", d["active"] == 2, d)
    txt = plus.class_week_recap_text()
    check("٢ نص الدقة", "دقة الفصل: <b>50%</b>" in txt, txt)

    # ---------- ٣) أضعف دروس الفصل في الملخص
    for ex in range(2):
        plus._exec("INSERT OR REPLACE INTO exercise_marks(user_id, level, lesson, ex_index, mark, ts) "
                   "VALUES (?,?,?,?,?,?)", (U, 1, 3, ex, "review", t.isoformat()))
    d = plus.class_week_recap()
    check("٣ أضعف درس", d["weak"] and d["weak"][0]["lesson"] == 3, d["weak"])
    check("٣ نص أضعف", "أضعف دروس الفصل" in plus.class_week_recap_text(),
          plus.class_week_recap_text())

    # ---------- ٤) خط الامتحانات: فاضي
    check("٤ فاضي", plus.exam_timeline(U) == [], plus.exam_timeline(U))
    check("٤ نص", "مفيش امتحانات مسجلة" in plus.exam_timeline_text(U), plus.exam_timeline_text(U))

    # ---------- ٥) خط الامتحانات: فايت وجاي
    plus.set_level_exam(U, 1, (t - dt.timedelta(days=5)).isoformat())
    plus.set_level_exam(U, 2, (t + dt.timedelta(days=3)).isoformat())
    plus.set_exam_goal(U, 1, 70)
    plus._exec("INSERT OR REPLACE INTO px_realexam(user_id, level, score, total, ts) "
               "VALUES (?,?,?,?,?)", (U, 1, 15, 20, t.isoformat() + " 08:00:00"))
    rows = plus.exam_timeline(U)
    check("٥ صفين", len(rows) == 2, rows)
    check("٥ الأول عدّى", rows[0]["days"] < 0 and rows[0]["pct"] == 75, rows)
    check("٥ التاني جاي", rows[1]["days"] == 3 and rows[1]["pct"] is None, rows)
    txt = plus.exam_timeline_text(U)
    check("٥ نص عدّى", "عدّى" in txt, txt)
    check("٥ نص فوق الهدف", "فوق الهدف" in txt, txt)
    check("٥ نص الجاي", "فاضل 3 يوم" in txt, txt)

    # ---------- ٦) الأوامر متسجلة
    names = [c for h in plus.command_handlers() for c in h.commands]
    for c in ("classweekrecap", "examlist"):
        check("أمر %s متسجل" % c, c in names, names[-6:])
    h = plus.help_lines()
    check("الدليل فيه examlist", "/examlist" in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
