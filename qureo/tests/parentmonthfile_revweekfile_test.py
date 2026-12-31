#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /parentmonthfile (تقرير الشهر) + /revweekfile (خطة الأسبوع كملف) — كوريو.

    python tests/parentmonthfile_revweekfile_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-pmf-")
os.environ["DB_PATH"] = str(Path(TMP) / "pmf.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 370501


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "يوسف", "تالتة ثانوي", "معهد", "01000000001")
    db.touch_student(U, "يوسف", "يوسف")
    t = plus.today()

    # ---------- ١) تقرير الشهر
    path, info = plus.parent_month_file(U)
    check("التقرير اتجهّز", bool(path), info)
    check("اسم الملف", info == "parent-month.txt", info)
    body = Path(path).read_text(encoding="utf-8")
    check("فيه العنوان", "تقرير الشهر للأهل" in body, body[:200])
    check("فيه التاريخ", t.isoformat() in body, body[:200])
    check("فيه الدروس", "الدروس اللي خلّصها" in body, body[:400])
    check("فيه الأسئلة", "الأسئلة اللي حلها" in body, body[:400])
    check("فيه قسم الدعم", "محتاج دعم فيه" in body, body[:600])

    # ---------- ٢) بيانات تخلي التقرير يبان
    for i in (1, 2, 3):
        db.mark_lesson(U, 3, i)
    plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct) "
               "VALUES(?,?,?,?)", (U, 3, 0, 1))
    plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct) "
               "VALUES(?,?,?,?)", (U, 3, 1, 0))
    plus._ensure_attend()
    plus._exec("INSERT INTO px_attend(session,user_id,at) VALUES(?,?,?)",
               ("2026-12-30 10:00:00.000", U, "2026-12-30 10:05:00"))
    plus._exec("INSERT INTO px_offline(user_id,level,minutes,src,day) VALUES(?,?,?,?,?)",
               (U, 3, 45, "الكتاب", t.isoformat()))
    path, info = plus.parent_month_file(U)
    body = Path(path).read_text(encoding="utf-8")
    check("الدروس ٣", "3 درس" in body, body[:400])
    check("الأسئلة ٢", "2 (50% صح)" in body, body[:400])
    check("مذاكرة برّه البوت", "45 دقيقة" in body, body[:600])
    check("الحضور", "الحضور: 1 من 1" in body, body[:600])

    # ---------- ٣) خطة الأسبوع كملف
    path, info = plus.rev_week_file(U)
    check("مفيش امتحانات: مفيش ملف", path is None, info)
    check("الرسالة بتوجه", "examdate" in info, info)

    plus.set_level_exam(U, 3, (t + dt.timedelta(days=3)).isoformat())
    path, info = plus.rev_week_file(U)
    check("الملف اتجهّز", bool(path), info)
    check("اسم ملف الخطة", info == "rev-week.txt", info)
    body = Path(path).read_text(encoding="utf-8")
    check("فيه العنوان", "خطة مراجعة الأسبوع" in body, body[:200])
    check("فيه المستوى", "مستوى 3" in body, body[:400])
    check("فيه بعد ٣ أيام", "بعد 3 يوم" in body, body[:400])
    check("فيه حالة الدروس", ("دروس فاضلة" in body or "الدروس خلصت" in body), body[:600])
    check("فيه نصيحة revday", "revday" in body, body[-200:])

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
