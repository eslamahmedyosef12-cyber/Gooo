#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: تقرير الأهل الشهري /parentmonth + نومك قبل الامتحان /sleepexam (كوريو).

    python tests/parentmonth_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-pm-")
os.environ["DB_PATH"] = str(Path(TMP) / "pm.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 401101
B = 401102


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def add_attempt(uid, correct=1, day=None):
    day = day or plus.today().isoformat()
    plus._exec("INSERT INTO attempts(user_id, level, question, correct, created) "
               "VALUES(?,?,?,?,?)",
               (int(uid), 1, "س", int(correct), "%s 10:00:00" % day))


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "سامي٥٩", "أولى ثانوي", "معهد", "01000000151")
    db.touch_student(A, "سامي٥٩", "سامي٥٩")
    db.register_user(B, "منير٥٩", "أولى ثانوي", "معهد", "01000000152")

    # تقرير شهري فاضي
    m = plus.month_stats(A, 30)
    check("مفيش إجابات", m["answers"] == 0, m)
    t = plus.parent_month_text(A)
    check("فيه العنوان", "آخر ٣٠ يوم" in t, t[:200])
    check("فيه الاسم", "سامي٥٩" in t, t[:300])
    check("فيه الخطة", "الخطة" in t, t[:900])

    # نشاط
    for _ in range(6):
        add_attempt(A, 1)
    for _ in range(4):
        add_attempt(A, 0)
    m = plus.month_stats(A, 30)
    check("١٠ إجابات", m["answers"] == 10, m)
    check("٦ صح", m["correct"] == 6, m)
    check("دقة ٦٠", m["acc"] == 60, m)

    # نشاط قديم بره النافذة
    old = (plus.today() - dt.timedelta(days=45)).isoformat()
    add_attempt(A, 1, day=old)
    check("٧ أيام", plus.month_stats(A, 7)["answers"] == 10, plus.month_stats(A, 7))
    check("٥٠ يوم", plus.month_stats(A, 50)["answers"] == 11, plus.month_stats(A, 50))

    # نوم وبرّه البوت في التقرير
    plus.sleep_add(A, 7)
    plus.offline_add(A, 3, 60)
    t = plus.parent_month_text(A)
    check("فيه النوم", "متوسط النوم" in t, t[:900])
    check("فيه برّه البوت", "برّه البوت" in t, t[:900])

    # نوم قبل الامتحان
    t = plus.sleep_exam_text(A)
    check("مفيش امتحان", "مسجلتش تاريخ امتحان" in t, t[:200])

    plus.set_exam_date(A, (plus.today() + dt.timedelta(days=5)).isoformat())
    t = plus.sleep_exam_text(A)
    check("فيه الأيام", "5" in t, t[:300])
    check("فيه المتوسط", "متوسط" in t, t[:500])
    check("فيه نصيحة", "👌" in t or "⚠️" in t, t[:700])

    # نوم قليل
    y = (plus.today() - dt.timedelta(days=1)).isoformat()
    plus.sleep_add(A, 5, day=y)
    plus.sleep_add(A, 5, day=(plus.today() - dt.timedelta(days=2)).isoformat())
    plus.sleep_add(A, 5, day=(plus.today() - dt.timedelta(days=3)).isoformat())
    t = plus.sleep_exam_text(A)
    check("تحذير النوم القليل", "نومك قليل" in t or "ليالي قليلة" in t, t[:700])

    h = plus.help_lines()
    check("الدليل فيه parentmonth", "/parentmonth" in h)
    check("الدليل فيه sleepexam", "/sleepexam" in h)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات تقرير-الأهل-الشهري ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
