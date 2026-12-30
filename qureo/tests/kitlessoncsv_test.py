#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /kitcsv + /lessoncsv في كوريو."""
import csv
import io as _io
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-kl-")
os.environ["DB_PATH"] = str(Path(TMP) / "kl.db")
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
    uid = 9601
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")

    # ---------- 1) ملف الشنطة
    rows = rows_of(plus.kit_csv(uid))
    check("هيدر الشنطة", rows[0] == ["item", "done"], rows[0])
    check("فيه عناصر", len(rows) > 1, len(rows))
    check("كله مش جاهز", all(r[1] == "0" for r in rows[1:]), rows[1:3])

    plus.kit_done_all(uid)
    rows = rows_of(plus.kit_csv(uid))
    check("بقى جاهز", all(r[1] == "1" for r in rows[1:]), rows[1:3])

    # ---------- 2) ملف الدروس
    rows = rows_of(plus.lessons_csv(uid))
    check("هيدر الدروس", rows[0] == ["level", "lesson", "seen_at"], rows[0])
    check("مفيش دروس", len(rows) == 1, rows)

    with plus.db.connection() as c:
        for lv, ls in ((1, "درس ١"), (2, "درس ٢")):
            c.execute("INSERT OR REPLACE INTO lesson_progress(user_id,level,lesson,seen_at) "
                      "VALUES(?,?,?,?)", (uid, lv, ls, plus.today().isoformat()))

    rows = rows_of(plus.lessons_csv(uid))
    check("صفين دروس", len(rows) == 3, rows)
    check("مستوى ١", rows[1][0] == "1", rows[1])
    check("اسم الدرس", rows[1][1] == "درس ١", rows[1])

    cmds = [getattr(h, "commands", None) for h in plus.command_handlers()]
    check("أمر kitcsv متسجل", any(c and "kitcsv" in c for c in cmds), cmds[:5])
    check("أمر lessoncsv متسجل", any(c and "lessoncsv" in c for c in cmds), cmds[:5])

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات ملف الشنطة والدروس ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
