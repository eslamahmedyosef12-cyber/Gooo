#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: تقويم امتحانات الفصل /classexams + تقرير الأهل الغني (كوريو).

    python tests/classexams_parentreport_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-ce-")
os.environ["DB_PATH"] = str(Path(TMP) / "ce.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B = 230001, 230002


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "ياسمين٢٠"), (B, "عمر٢٠")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "0100000000%d" % (uid % 10))
        db.touch_student(uid, name, name)

    # ---------- classexams
    check("مفيش امتحانات", plus.class_exams() == [], plus.class_exams())
    check("نص فاضي", "مفيش امتحانات" in plus.class_exams_text(),
          plus.class_exams_text()[:200])

    d1 = (plus.today() + dt.timedelta(days=4)).isoformat()
    d2 = (plus.today() + dt.timedelta(days=11)).isoformat()
    plus.set_level_exam(A, "3", d1)
    plus.set_level_exam(B, "3", d1)
    plus.set_level_exam(B, "5", d2)

    rows = plus.class_exams()
    check("٢ أيام", len(rows) == 2, rows)
    check("الأقرب الأول", rows[0]["date"] == d1, rows)
    check("٢ طلاب في اليوم الأول", len(rows[0]["students"]) == 2, rows[0])
    check("المستوى م٣ مرة", rows[0]["levels"].get(3) == 2, rows[0]["levels"])
    check("اليوم التاني طالب واحد", len(rows[1]["students"]) == 1, rows[1])

    txt = plus.class_exams_text()
    check("النص فيه اليوم", d1[5:] in txt, txt[:400])
    check("النص فيه طالب", "طالب" in txt, txt[:400])

    # امتحان بعيد بره المدى
    plus.set_level_exam(B, "7", (plus.today() + dt.timedelta(days=40)).isoformat())
    check("البعيد مش في ٢١ يوم", len(plus.class_exams(21)) == 2, plus.class_exams(21))
    check("البعيد يظهر في ٦٠ يوم", len(plus.class_exams(60)) == 3, plus.class_exams(60))

    # ---------- parent report
    plus._ensure_attend()
    sess = plus.now().strftime("%Y-%m-%d %H:%M:%S") + ".001"
    plus._exec("INSERT OR REPLACE INTO px_attend(session,user_id,at) VALUES(?,?,?)",
               (sess, A, sess))
    plus._exec("INSERT OR REPLACE INTO lesson_progress(user_id,level,lesson,seen_at) "
               "VALUES(?,?,?,?)",
               (A, 1, 1, (plus.today() - dt.timedelta(days=9)).isoformat() + " 10:00:00"))

    txt = plus.parent_report_text(A)
    check("التقرير فيه الحضور", "الحضور" in txt, txt[:800])
    check("التقرير فيه المراجعة", "مراجعة" in txt, txt[:900])
    check("التقرير فيه الامتحان", "امتحان" in txt, txt[:900])
    check("التقرير فيه اسم الطالب", "ياسمين٢٠" in txt, txt[:400])

    # طالب من غير بيانات
    txt = plus.parent_report_text(B)
    check("تقرير B من غير حضور", "الحضور" in txt, txt[:800])

    # ---------- الأوامر متسجلة
    src = (ROOT / "plus.py").read_text(encoding="utf-8")
    check("أمر /classexams متسجل", 'CommandHandler("classexams"' in src)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات تقويم الامتحانات وتقرير الأهل ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
