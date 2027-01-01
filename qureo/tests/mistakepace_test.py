#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /mistakepace (وتيرة الأخطاء) + /weekrecap (ملخص الأسبوع) — كوريو.

    python tests/mistakepace_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-mp-")
os.environ["DB_PATH"] = str(Path(TMP) / "mp.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 376501


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "يوسف", "تالتة ثانوي", "معهد", "01000000005")
    db.touch_student(U, "يوسف", "يوسف")
    t = plus.today()

    # ---------- ١) مفيش أخطاء
    b = plus.mistake_pace(U)
    check("١ صفر", b["total"] == 0, b)
    check("١ نص", "مفيش أخطاء مفتوحة" in plus.mistake_pace_text(U), plus.mistake_pace_text(U))

    # ---------- ٢) أخطاء + امتحان قريب
    for i in range(5):
        plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered, seen_at) "
                   "VALUES (?,?,?,?,?,?)", (U, 1, i, 1, 0, (t - dt.timedelta(days=i)).isoformat()))
    plus.set_exam_date(U, (t + dt.timedelta(days=5)).isoformat())
    b = plus.mistake_pace(U)
    check("٢ الإجمالي", b["total"] == 5, b)
    check("٢ الأيام", b["days_left"] == 5, b)
    check("٢ في اليوم", b["per_day"] == 1, b)
    check("٢ الأقدم", b["oldest"] == (t - dt.timedelta(days=4)).isoformat(), b)
    txt = plus.mistake_pace_text(U)
    check("٢ نص الوتيرة", "سؤال في اليوم" in txt, txt)

    # ---------- ٣) واحد اتقفل
    plus._exec("UPDATE mistakes SET mastered=1 WHERE user_id=? AND level=1 AND qidx=0", (U,))
    b = plus.mistake_pace(U)
    check("٣ الإجمالي قل", b["total"] == 4, b)
    check("٣ المقفول", b["fixed"] == 1, b)
    check("٣ النص", "قفلت <b>1</b>" in plus.mistake_pace_text(U), plus.mistake_pace_text(U))

    # ---------- ٤) من غير امتحان
    plus._exec("DELETE FROM px_meta WHERE key=?", ("exam:%d" % U,))
    b = plus.mistake_pace(U)
    check("٤ مفيش وتيرة", b["per_day"] is None, b)
    check("٤ نص أسبوع", "أسبوع" in plus.mistake_pace_text(U), plus.mistake_pace_text(U))

    # ---------- ٥) ملخص الأسبوع فاضي
    d = plus.week_recap(U)
    check("٥ مفيش إجابات", d["answers"] == 0 and d["acc"] == 0, d)
    check("٥ مفيش دروس", d["lessons"] == 0, d)
    check("٥ نص صفر", "أسئلة حلّيتها: <b>0</b>" in plus.week_recap_text(U), plus.week_recap_text(U))

    # ---------- ٦) نشاط الأسبوع
    plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id, level, qidx, correct, answered_at) "
               "VALUES (?,?,?,?,?)", (U, 1, 10, 1, t.isoformat() + " 10:00:00"))
    plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id, level, qidx, correct, answered_at) "
               "VALUES (?,?,?,?,?)", (U, 1, 11, 0, t.isoformat() + " 10:05:00"))
    plus.db.mark_lesson(U, 1, 1)
    plus._exec("UPDATE lesson_progress SET seen_at=? WHERE user_id=?", (t.isoformat(), U))
    d = plus.week_recap(U)
    check("٦ الإجابات", d["answers"] == 2, d)
    check("٦ الدقة", d["acc"] == 50, d)
    check("٦ الدروس", d["lessons"] == 1, d)
    check("٦ أيام النشاط", d["active_days"] == 1, d)
    txt = plus.week_recap_text(U)
    check("٦ نص الدقة", "دقة <b>50%</b>" in txt, txt)

    # ---------- ٧) نشاط قديم مش بيتحسب
    old = (t - dt.timedelta(days=20)).isoformat() + " 09:00:00"
    plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id, level, qidx, correct, answered_at) "
               "VALUES (?,?,?,?,?)", (U, 1, 12, 1, old))
    d = plus.week_recap(U)
    check("٧ القديم برّا", d["answers"] == 2, d)

    # ---------- ٨) هدف الأسبوع في الملخص
    plus.set_weekly_goal(U, 4)
    d = plus.week_recap(U)
    check("٨ الهدف", d["goal"] == 4, d)
    check("٨ النص", "هدف الأسبوع" in plus.week_recap_text(U), plus.week_recap_text(U))

    # ---------- ٩) الأوامر متسجلة
    names = [c for h in plus.command_handlers() for c in h.commands]
    for c in ("mistakepace", "weekrecap"):
        check("أمر %s متسجل" % c, c in names, names[-6:])
    h = plus.help_lines()
    for c in ("/mistakepace", "/weekrecap"):
        check("الدليل فيه %s" % c, c in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
