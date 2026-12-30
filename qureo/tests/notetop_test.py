#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /notetop + /focuscsv في كوريو."""
import csv
import io as _io
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-nt-")
os.environ["DB_PATH"] = str(Path(TMP) / "nt.db")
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
    uid = 9701
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")
    t = plus.today()

    # ---------- 1) الملاحظات مستوى بمستوى
    txt = plus.note_top_text(uid)
    check("من غير ملاحظات بيقول", "/note 2" in txt, txt[:200])

    with plus.db.connection() as c:
        for lv, n in ((2, 3), (3, 1)):
            for i in range(n):
                c.execute("INSERT INTO px_notes(user_id,level,body) VALUES(?,?,?)",
                          (uid, lv, "ملاحظة %d" % i))
        for qi in (1, 2):
            c.execute("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
                      "VALUES(?,?,?,?,?,?)", (uid, 4, qi, 2, 0, t.isoformat()))

    rows = plus.note_top_rows(uid)
    check("مستويين", len(rows) == 2, rows)
    check("الأول ٢ بـ٣", rows[0]["level"] == 2 and rows[0]["n"] == 3, rows[0])
    txt = plus.note_top_text(uid)
    check("النص فيه الإجمالي", "إجمالي" in txt, txt[:300])
    check("بيحذر من مستوى ٤", "مستوى 4" in txt, txt[:500])

    # ---------- 2) ملف جلسات التركيز
    rows = rows_of(plus.focus_csv(uid))
    check("هيدر الجلسات", rows[0] == ["started", "minutes", "state"], rows[0])
    check("مفيش جلسات", len(rows) == 1, rows)

    with plus.db.connection() as c:
        c.execute("INSERT INTO px_focus(user_id,minutes,started,ends,state) VALUES(?,?,?,?,?)",
                  (uid, 30, t.isoformat() + " 09:00:00", t.isoformat() + " 09:30:00", "done"))
    rows = rows_of(plus.focus_csv(uid))
    check("صف جلسة", len(rows) == 2, rows)
    check("٣٠ دقيقة", rows[1][1] == "30", rows[1])
    check("الحالة done", rows[1][2] == "done", rows[1])

    cmds = [getattr(h, "commands", None) for h in plus.command_handlers()]
    check("أمر notetop متسجل", any(c and "notetop" in c for c in cmds), cmds[:5])
    check("أمر focuscsv متسجل", any(c and "focuscsv" in c for c in cmds), cmds[:5])

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات الملاحظات بالمستويات وملف الجلسات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
