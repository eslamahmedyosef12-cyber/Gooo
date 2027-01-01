#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /reviewdays (مراجعة الدروس على الأيام) + /goalpace (وتيرة الهدف) — كوريو.

    python tests/reviewdays_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-rd-")
os.environ["DB_PATH"] = str(Path(TMP) / "rd.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 385301


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "يوسف", "تالتة ثانوي", "معهد", "01000000020")
    db.touch_student(U, "يوسف", "يوسف")
    t = plus.today()

    # ---------- ١) مفيش مراجعات
    b = plus.review_days_board(U)
    check("١ صفر", b["due"] == 0, b)
    check("١ نص", "مفيش دروس مستحقة" in plus.review_days_text(U), plus.review_days_text(U))

    # ---------- ٢) دروس مستحقة
    for lv, ls in ((1, 1), (1, 2), (1, 3)):
        plus.db.mark_lesson(U, lv, ls)
    plus._exec("UPDATE lesson_progress SET seen_at=? WHERE user_id=?",
               ((t - dt.timedelta(days=10)).isoformat(), U))
    b = plus.review_days_board(U)
    check("٢ مستحق", b["due"] == 3, b)
    check("٢ مفيش امتحان", b["days"] is None, b)
    txt = plus.review_days_text(U)
    check("٢ نص في اليوم", "في اليوم" in txt, txt)

    # ---------- ٣) مع امتحان قريب
    plus.set_level_exam(U, 2, (t + dt.timedelta(days=3)).isoformat())
    b = plus.review_days_board(U)
    check("٣ الأيام", b["days"] == 3, b)
    check("٣ المستوى", b["lv"] == 2, b)
    check("٣ في اليوم", b["per_day"] == 1, b)
    txt = plus.review_days_text(U)
    check("٣ نص الامتحان", "امتحان مستوى 2" in txt, txt)

    # ---------- ٤) وتيرة الهدف: مفيش امتحان
    plus._exec("DELETE FROM px_meta WHERE key=?", ("lvexams:%d" % U,))
    b = plus.goal_pace(U)
    check("٤ مفيش مستوى", b["lv"] is None, b)
    check("٤ نص", "مفيش امتحان مسجل" in plus.goal_pace_text(U), plus.goal_pace_text(U))

    # ---------- ٥) وتيرة الهدف: مفيش هدف
    plus.set_level_exam(U, 2, (t + dt.timedelta(days=5)).isoformat())
    b = plus.goal_pace(U)
    check("٥ مفيش هدف", b["goal"] == 0, b)
    check("٥ نص الهدف", "/examgoal 2" in plus.goal_pace_text(U), plus.goal_pace_text(U))

    # ---------- ٦) وتيرة الهدف: ناقص نقاط
    plus.set_exam_goal(U, 2, 90)
    b = plus.goal_pace(U)
    check("٦ الهدف", b["goal"] == 90, b)
    check("٦ الجاهزية", b["ready"] >= 0, b)
    check("٦ الناقص", b["need"] == max(0, 90 - b["ready"]), b)
    txt = plus.goal_pace_text(U)
    check("٦ نص", ("محتاج" in txt) or ("عند هدفك" in txt), txt)

    # ---------- ٧) وتيرة الهدف: فوق الهدف
    plus.set_exam_goal(U, 2, 5)
    b = plus.goal_pace(U)
    check("٧ مش محتاج", b["need"] <= 0, b)
    check("٧ نص فوق", "عند هدفك" in plus.goal_pace_text(U), plus.goal_pace_text(U))

    # ---------- ٨) الأوامر متسجلة
    names = [c for h in plus.command_handlers() for c in h.commands]
    for c in ("reviewdays", "goalpace"):
        check("أمر %s متسجل" % c, c in names, names[-6:])
    h = plus.help_lines()
    for c in ("/reviewdays", "/goalpace"):
        check("الدليل فيه %s" % c, c in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
