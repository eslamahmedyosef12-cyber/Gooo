#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /notescsv + /quizcsv في كوريو."""
import csv
import io as _io
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-ex-")
os.environ["DB_PATH"] = str(Path(TMP) / "ex.db")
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
    uid = 9201
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")
    t = plus.today()

    # ---------- 1) ملاحظات CSV
    blob = plus.notes_csv(uid)
    rows = rows_of(blob)
    check("هيدر الملاحظات", rows[0] == ["level", "note", "date"], rows[0])
    check("مفيش صفوف", len(rows) == 1, rows)

    with plus.db.connection() as c:
        c.execute("INSERT INTO px_notes(user_id,level,body,ts) VALUES(?,?,?,?)",
                  (uid, 2, "ملاحظة مهمة", t.isoformat() + " 10:00:00"))
        c.execute("INSERT INTO px_notes(user_id,level,body,ts) VALUES(?,?,?,?)",
                  (uid, 3, "ملاحظة تانية", t.isoformat() + " 11:00:00"))

    rows = rows_of(plus.notes_csv(uid))
    check("صفين", len(rows) == 3, rows)
    check("المستوى 2", rows[1][0] == "2", rows[1])
    check("النص موجود", rows[1][1] == "ملاحظة مهمة", rows[1])
    check("التاريخ موجود", rows[1][2] == t.isoformat(), rows[1])

    # ---------- 2) إجابات CSV
    rows = rows_of(plus.quiz_csv(uid))
    check("هيدر الإجابات", rows[0] == ["level", "question_index", "correct", "answered_at"], rows[0])

    with plus.db.connection() as c:
        for i, ok in ((1, 1), (2, 0)):
            c.execute("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct,answered_at) "
                      "VALUES(?,?,?,?,?)",
                      (uid, 1, i, ok, t.isoformat() + " 09:00:00"))

    rows = rows_of(plus.quiz_csv(uid))
    check("صفين إجابات", len(rows) == 3, rows)
    check("الأول صح", rows[1][2] == "1", rows[1])
    check("التاني غلط", rows[2][2] == "0", rows[2])

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات ملفات الملاحظات والإجابات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
