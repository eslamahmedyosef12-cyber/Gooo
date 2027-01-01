#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: سطور الهدف والميزانية في /today + مقارنة الوتيرة في /studybudget — كوريو.

    python tests/today_extra_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-te-")
os.environ["DB_PATH"] = str(Path(TMP) / "te.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 383101


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "يوسف", "تالتة ثانوي", "معهد", "01000000009")
    db.touch_student(U, "يوسف", "يوسف")
    t = plus.today()

    # ---------- ١) /today من غير هدف ولا مستحق
    txt = plus.today_text(U)
    check("١ مفيش هدف", "هدف الأسبوع" not in txt, txt[-200:])
    check("١ مفيش ميزانية", "على قد الأيام" not in txt, txt[-200:])

    # ---------- ٢) هدف أسبوعي يظهر في /today
    plus.set_weekly_goal(U, 5)
    plus.db.mark_lesson(U, 1, 1)
    plus._exec("UPDATE lesson_progress SET seen_at=? WHERE user_id=?", (t.isoformat(), U))
    txt = plus.today_text(U)
    check("٢ هدف الأسبوع", "هدف الأسبوع: <b>1/5</b>" in txt, txt[-300:])

    # ---------- ٣) ميزانية المراجعة تظهر مع امتحان ومستحق
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered, seen_at) "
               "VALUES (?,?,?,?,?,?)", (U, 1, 0, 2, 0, t.isoformat()))
    plus.set_level_exam(U, 1, (t + dt.timedelta(days=4)).isoformat())
    plus.set_exam_date(U, (t + dt.timedelta(days=4)).isoformat())
    txt = plus.today_text(U)
    check("٣ الميزانية", "على قد الأيام الباقية: <b>1</b> حاجة في اليوم" in txt, txt[-300:])

    # ---------- ٤) studybudget بيقارن الوتيرة
    b = plus.study_budget(U)
    check("٤ المطلوب", b["per_day"] == 1, b)
    txt = plus.study_budget_text(U)
    check("٤ فيه مقارنة", ("كفاية للمنهج" in txt) or ("المطلوب" in txt), txt)

    # ---------- ٥) وتيرة أقل من المطلوب
    plus._exec("UPDATE mistakes SET hits=5 WHERE user_id=?", (U,))
    for i in range(1, 9):
        plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered, seen_at) "
                   "VALUES (?,?,?,?,?,?)", (U, 1, i, 1, 0, t.isoformat()))
    plus.set_level_exam(U, 1, (t + dt.timedelta(days=2)).isoformat())
    b = plus.study_budget(U)
    check("٥ المطلوب أكبر", b["per_day"] >= 3, b)
    txt = plus.study_budget_text(U)
    check("٥ نص أقل", "المطلوب" in txt and "درس/يوم" in txt, txt)

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
