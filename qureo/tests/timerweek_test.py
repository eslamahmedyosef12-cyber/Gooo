#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /timerweek (دقايق الأسبوع) + /parentstudy (نص للأهل عن المجهود) — كوريو.

    python tests/timerweek_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-tw-")
os.environ["DB_PATH"] = str(Path(TMP) / "tw.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 390801


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "يوسف", "تالتة ثانوي", "معهد", "01000000025")
    db.touch_student(U, "يوسف", "يوسف")
    t = plus.today()

    # ---------- ١) مفيش دقايق
    b = plus.timer_week_board(U)
    check("١ سبعة أيام", len(b["days"]) == 7, b)
    check("١ صفر", b["total"] == 0, b)
    check("١ نص", "مفيش دقايق مسجلة" in plus.timer_week_text(U), plus.timer_week_text(U))
    check("١ نص الأهل", "مفيش دقايق مذاكرة" in plus.parent_study_text(U), plus.parent_study_text(U))

    # ---------- ٢) دقايق النهارده
    plus.note_event(U, "study_minutes", "45")
    b = plus.timer_week_board(U)
    check("٢ الإجمالي", b["total"] == 45, b)
    check("٢ آخر يوم", b["days"][-1]["min"] == 45, b)
    check("٢ المتوسط", b["avg"] == 6, b)
    check("٢ أحسن يوم", b["best"] and b["best"]["min"] == 45, b)
    txt = plus.timer_week_text(U)
    check("٢ نص الإجمالي", "الإجمالي: <b>45</b>" in txt, txt)

    # ---------- ٣) دقايق يوم تاني
    plus.note_event(U, "study_minutes", "30")
    plus._exec("UPDATE px_events SET ts=? WHERE user_id=? AND kind='study_minutes' "
               "AND CAST(data AS INTEGER)=30",
               ((dt.datetime.utcnow() - dt.timedelta(days=2)).strftime("%Y-%m-%d %H:%M:%S"), U))
    b = plus.timer_week_board(U)
    check("٣ الإجمالي", b["total"] == 75, b)
    check("٣ يومين", len([d for d in b["days"] if d["min"]]) == 2, b)

    # ---------- ٤) دقايق أقدم من أسبوع مش بتتحسب
    plus.note_event(U, "study_minutes", "99")
    plus._exec("UPDATE px_events SET ts=? WHERE user_id=? AND kind='study_minutes' "
               "AND CAST(data AS INTEGER)=99",
               ((dt.datetime.utcnow() - dt.timedelta(days=20)).strftime("%Y-%m-%d %H:%M:%S"), U))
    b = plus.timer_week_board(U)
    check("٤ القديم برّا", b["total"] == 75, b)

    # ---------- ٥) نص الأهل
    txt = plus.parent_study_text(U)
    check("٥ العنوان", "نص للأهل عن المجهود" in txt, txt)
    check("٥ الساعات", "ساعة" in txt, txt)
    check("٥ المتوسط", "متوسط" in txt, txt)
    check("٥ الأمر", "/timerweek" in txt, txt)

    # ---------- ٦) الأوامر متسجلة
    names = [c for h in plus.command_handlers() for c in h.commands]
    for c in ("timerweek", "parentstudy"):
        check("أمر %s متسجل" % c, c in names, names[-6:])
    h = plus.help_lines()
    for c in ("/timerweek", "/parentstudy"):
        check("الدليل فيه %s" % c, c in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
