#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examcsv + /mockcsv في كوريو."""
import csv
import io as _io
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-ec3-")
os.environ["DB_PATH"] = str(Path(TMP) / "ec3.db")
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "900001"

import plus  # noqa: E402

FAILS = []


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def rows_of(blob):
    return list(csv.reader(_io.StringIO(blob.decode("utf-8-sig"))))


def main():
    plus.db.init_db()
    plus.ensure()
    uid = 9301
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")
    t = plus.today()

    # ---------- 1) ملف الامتحانات
    rows = rows_of(plus.exams_csv(uid))
    check("هيدر الامتحانات", rows[0] == ["level", "score", "total", "percent", "date"], rows[0])
    check("مفيش صفوف", len(rows) == 1, rows)

    with plus.db.connection() as c:
        c.execute("INSERT OR REPLACE INTO px_realexam(user_id,level,score,total,ts) "
                  "VALUES(?,?,?,?,?)", (uid, 3, 17, 20, t.isoformat() + " 10:00:00"))
        c.execute("INSERT OR REPLACE INTO px_realexam(user_id,level,score,total,ts) "
                  "VALUES(?,?,?,?,?)", (uid, 2, 12, 20, t.isoformat() + " 11:00:00"))

    rows = rows_of(plus.exams_csv(uid))
    check("صفين", len(rows) == 3, rows)
    check("النسبة 85", rows[1][3] == "85", rows[1])
    check("النسبة 60", rows[2][3] == "60", rows[2])
    check("التاريخ", rows[1][4] == t.isoformat(), rows[1])

    # ---------- 2) ملف المحاكاة
    rows = rows_of(plus.mocks_csv(uid))
    check("هيدر المحاكاة", rows[0] == ["started", "score", "total", "percent"], rows[0])

    with plus.db.connection() as c:
        c.execute("INSERT INTO px_mock(user_id,picked,answers,started,deadline,state,score,total) "
                  "VALUES(?,?,?,?,?,?,?,?)",
                  (uid, "{}", "{}", t.isoformat() + " 09:00:00",
                   t.isoformat() + " 09:10:00", "done", 7, 10))

    rows = rows_of(plus.mocks_csv(uid))
    check("صف محاكاة", len(rows) == 2, rows)
    check("النسبة 70", rows[1][3] == "70", rows[1])

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات ملفات الامتحانات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
