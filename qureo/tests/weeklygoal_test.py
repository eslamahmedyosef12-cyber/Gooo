#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /weeklygoal (هدف الأسبوع) + /weeklyspeed (وتيرتي) — كوريو.

    python tests/weeklygoal_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-wg-")
os.environ["DB_PATH"] = str(Path(TMP) / "wg.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 375401


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "يوسف", "تالتة ثانوي", "معهد", "01000000004")
    db.touch_student(U, "يوسف", "يوسف")
    t = plus.today()

    # ---------- ١) مفيش هدف
    check("١ الهدف صفر", plus.weekly_goal(U) == 0, plus.weekly_goal(U))
    txt = plus.weekly_goal_text(U)
    check("١ نص", "مفيش هدف أسبوعي" in txt, txt)
    check("١ أمر", "/weeklygoal 5" in txt, txt)

    # ---------- ٢) تحديد هدف
    ok, msg = plus.set_weekly_goal(U, 5)
    check("٢ اتحدد", ok and "5" in msg, msg)
    check("٢ الهدف", plus.weekly_goal(U) == 5, plus.weekly_goal(U))
    b = plus.weekly_goal_board(U)
    check("٢ اللوحة", b["goal"] == 5 and b["done"] == 0, b)
    check("٢ أيام الأسبوع", 1 <= b["days_gone"] <= 7, b)
    txt = plus.weekly_goal_text(U)
    check("٢ نص 0/5", "<b>0/5</b>" in txt, txt)

    # ---------- ٣) دروس من أول الأسبوع
    plus.db.mark_lesson(U, 1, 1)
    plus.db.mark_lesson(U, 1, 2)
    plus._exec("UPDATE lesson_progress SET seen_at=? WHERE user_id=?", (t.isoformat(), U))
    check("٣ العد", plus.week_lessons_done(U) == 2, plus.week_lessons_done(U))
    b = plus.weekly_goal_board(U)
    check("٣ التقدم", b["done"] == 2 and b["pct"] == 40, b)
    txt = plus.weekly_goal_text(U)
    check("٣ نص 2/5", "<b>2/5</b>" in txt, txt)

    # ---------- ٤) درس قديم مش بيتحسب
    plus._exec("INSERT OR REPLACE INTO lesson_progress(user_id, level, lesson, seen_at) "
               "VALUES (?,?,?,?)", (U, 2, 1, (t - dt.timedelta(days=30)).isoformat()))
    check("٤ القديم برّا", plus.week_lessons_done(U) == 2, plus.week_lessons_done(U))

    # ---------- ٥) هدف اتحقق
    plus.set_weekly_goal(U, 2)
    txt = plus.weekly_goal_text(U)
    check("٥ خلص", "خلصت هدفك" in txt, txt)

    # ---------- ٦) إغلاق الهدف
    ok, msg = plus.set_weekly_goal(U, 0)
    check("٦ اتقفل", ok and plus.weekly_goal(U) == 0, msg)
    check("٦ رسالة", "اتقفل" in msg, msg)
    check("٦ رفض", plus.set_weekly_goal(U, 999)[0] is False, plus.set_weekly_goal(U, 999))

    # ---------- ٧) الوتيرة من غير امتحان
    b = plus.speed_board(U)
    check("٧ من غير مطلوب", b["required"] is None, b)
    check("٧ دروس الأسبوع", b["week"] == 2, b)
    txt = plus.speed_text(U)
    check("٧ نص", "مفيش امتحان متسجل" in txt, txt)

    # ---------- ٨) الوتيرة مع امتحان
    plus.set_exam_date(U, (t + dt.timedelta(days=10)).isoformat())
    b = plus.speed_board(U)
    check("٨ الأيام", b["days_left"] == 10, b)
    check("٨ المطلوب", b["required"] is not None and b["required"] > 0, b)
    txt = plus.speed_text(U)
    check("٨ نص المطلوب", "درس/يوم" in txt, txt)
    check("٨ نص التقييم", ("كفاية" in txt) or ("محتاج تزود" in txt), txt)

    # ---------- ٩) الأوامر متسجلة
    names = [c for h in plus.command_handlers() for c in h.commands]
    for c in ("weeklygoal", "weeklyspeed"):
        check("أمر %s متسجل" % c, c in names, names[-6:])
    h = plus.help_lines()
    for c in ("/weeklygoal", "/weeklyspeed"):
        check("الدليل فيه %s" % c, c in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
