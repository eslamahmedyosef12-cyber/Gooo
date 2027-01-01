#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /srsdue (بطاقات مستحقة) + /parentweekfile (تقرير الأسبوع للأهل) — كوريو.

    python tests/srsdue_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-sd-")
os.environ["DB_PATH"] = str(Path(TMP) / "sd.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 377601


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "يوسف", "تالتة ثانوي", "معهد", "01000000006")
    db.touch_student(U, "يوسف", "يوسف")
    t = plus.today()

    # ---------- ١) مفيش بطاقات
    b = plus.srs_pace(U)
    check("١ صفر", b["due"] == 0 and b["total"] == 0, b)
    check("١ نص", "معندكش بطاقات" in plus.srs_pace_text(U), plus.srs_pace_text(U))

    # ---------- ٢) بطاقات مستحقة
    for i in range(3):
        plus._exec("INSERT OR REPLACE INTO px_srs(user_id, level, qidx, due, reps) "
                   "VALUES (?,?,?,?,?)", (U, 1, i, (t - dt.timedelta(days=1)).isoformat(), 0))
    plus._exec("INSERT OR REPLACE INTO px_srs(user_id, level, qidx, due, reps) "
               "VALUES (?,?,?,?,?)", (U, 1, 9, (t + dt.timedelta(days=5)).isoformat(), 0))
    b = plus.srs_pace(U)
    check("٢ المستحق", b["due"] == 3, b)
    check("٢ الإجمالي", b["total"] == 4, b)
    txt = plus.srs_pace_text(U)
    check("٢ نص", "مستحق النهارده: <b>3</b>" in txt, txt)

    # ---------- ٣) الوتيرة مع امتحان
    plus.set_exam_date(U, (t + dt.timedelta(days=3)).isoformat())
    b = plus.srs_pace(U)
    check("٣ الأيام", b["days_left"] == 3, b)
    check("٣ في اليوم", b["per_day"] == 1, b)
    check("٣ نص الوتيرة", "بطاقة في اليوم" in plus.srs_pace_text(U), plus.srs_pace_text(U))

    # ---------- ٤) كله مستحق؟ لأ
    plus._exec("UPDATE px_srs SET due=? WHERE user_id=?", ((t + dt.timedelta(days=2)).isoformat(), U))
    b = plus.srs_pace(U)
    check("٤ مفيش مستحق", b["due"] == 0 and b["total"] == 4, b)
    check("٤ نص", "مفيش بطاقة مستحقة" in plus.srs_pace_text(U), plus.srs_pace_text(U))

    # ---------- ٥) تقرير الأسبوع للأهل كملف
    plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id, level, qidx, correct, answered_at) "
               "VALUES (?,?,?,?,?)", (U, 1, 20, 1, t.isoformat() + " 09:00:00"))
    plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id, level, qidx, correct, answered_at) "
               "VALUES (?,?,?,?,?)", (U, 1, 21, 0, t.isoformat() + " 09:10:00"))
    plus.set_level_exam(U, 2, (t + dt.timedelta(days=4)).isoformat())
    plus.set_exam_time(U, 2, "10:00")
    plus.set_exam_place(U, 2, "قاعة 1")
    path, name = plus.parent_week_file(U)
    check("٥ الملف", bool(path), (path, name))
    check("٥ الاسم", name == "parent-week.txt", name)
    body = ""
    if path:
        try:
            body = Path(path).read_text(encoding="utf-8")
        except OSError:
            body = ""
    check("٥ العنوان", "تقرير الأسبوع للأهل" in body, body[:120])
    check("٥ الأسئلة", "أسئلة حلها: 2" in body, body)
    check("٥ الامتحان", "مستوى 2" in body and "قاعة 1" in body, body)
    check("٥ الخلاصة", "الخلاصة:" in body, body)

    # ---------- ٦) الأوامر متسجلة
    names = [c for h in plus.command_handlers() for c in h.commands]
    for c in ("srsdue", "parentweekfile"):
        check("أمر %s متسجل" % c, c in names, names[-6:])
    h = plus.help_lines()
    for c in ("/srsdue", "/parentweekfile"):
        check("الدليل فيه %s" % c, c in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
