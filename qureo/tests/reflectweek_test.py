#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /reflectweek + /savedcsv في كوريو."""
import csv
import io as _io
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-rw-")
os.environ["DB_PATH"] = str(Path(TMP) / "rw.db")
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
    uid = 9901
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")
    t = plus.today()

    # ---------- 1) التأملات أسبوع بأسبوع
    txt = plus.reflect_week_text(uid)
    check("من غير تأمل بيقول", "/reflect" in txt, txt[:200])

    with plus.db.connection() as c:
        c.execute("INSERT OR REPLACE INTO px_reflect(user_id,week,body) VALUES(?,?,?)",
                  (uid, plus.week_key(t), "أسبوع صعب بس اتعلمت حاجات"))

    rows = plus.reflect_week_rows(uid)
    check("٦ أسابيع", len(rows) == 6, len(rows))
    check("الأسبوع ده مكتوب", rows[0]["chars"] > 0, rows[0])
    check("اللي فات فاضي", rows[1]["chars"] == 0, rows[1])
    txt = plus.reflect_week_text(uid)
    check("النص فيه عدد الأسابيع", "1</b> أسبوع" in txt, txt[:400])

    # ---------- 2) ملف المحفوظات
    rows = rows_of(plus.saved_csv(uid))
    check("هيدر المحفوظات", rows[0] == ["level", "question_index", "saved_on"], rows[0])
    check("مفيش محفوظات", len(rows) == 1, rows)

    with plus.db.connection() as c:
        c.execute("INSERT OR REPLACE INTO px_saved(user_id,level,qidx,ts) VALUES(?,?,?,?)",
                  (uid, 2, 5, t.isoformat() + " 10:00:00"))
    rows = rows_of(plus.saved_csv(uid))
    check("صف محفوظ", len(rows) == 2, rows)
    check("مستوى ٢", rows[1][0] == "2", rows[1])
    check("سؤال ٥", rows[1][1] == "5", rows[1])

    cmds = [getattr(h, "commands", None) for h in plus.command_handlers()]
    check("أمر reflectweek متسجل", any(c and "reflectweek" in c for c in cmds), cmds[:5])
    check("أمر savedcsv متسجل", any(c and "savedcsv" in c for c in cmds), cmds[:5])

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات التأملات والمحفوظات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
