#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /cmdfind + /mistakecsv في كوريو."""
import csv
import io as _io
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-cf-")
os.environ["DB_PATH"] = str(Path(TMP) / "cf.db")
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


def main():
    plus.db.init_db()
    plus.ensure()
    uid = 9801
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")
    t = plus.today()

    # ---------- 1) البحث في الأوامر
    rows = plus.cmd_lookup("امتحان")
    check("فيه نتايج", len(rows) > 0, len(rows))
    check("كله أوامر", all(c.startswith("/") for c, _d in rows), rows[:3])
    txt = plus.cmd_search_text("امتحان")
    check("النص فيه نتايج", "نتايج البحث" in txt, txt[:200])

    none = plus.cmd_lookup("zzzzz")
    check("كلمة غريبة مفيش", not none, none)
    txt2 = plus.cmd_search_text("zzzzz")
    check("النص بيقول مفيش", "مفيش أمر" in txt2, txt2[:200])

    empty = plus.cmd_search_text("")
    check("من غير كلمة بيشرح", "/cmdfind" in empty, empty[:200])

    # بحث بالكود
    by_code = plus.cmd_lookup("quizgoal")
    check("بحث بالكود", any(c == "/quizgoal" for c, _d in by_code), by_code)

    # ---------- 2) ملف الأخطاء
    blob = plus.mistakes_csv(uid)
    rows = list(csv.reader(_io.StringIO(blob.decode("utf-8-sig"))))
    check("هيدر الأخطاء", rows[0][0] == "level", rows[0])

    with plus.db.connection() as c:
        c.execute("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
                  "VALUES(?,?,?,?,?,?)", (uid, 2, 1, 3, 0, t.isoformat()))
    check("عدّاد الأخطاء", plus.mistakes_total(uid) >= 1, plus.mistakes_total(uid))
    blob = plus.mistakes_csv(uid)
    check("الملف فيه بيانات", len(blob) > 20, len(blob))

    cmds = [getattr(h, "commands", None) for h in plus.command_handlers()]
    check("أمر cmdfind متسجل", any(c and "cmdfind" in c for c in cmds), cmds[:5])
    check("أمر mistakecsv متسجل", any(c and "mistakecsv" in c for c in cmds), cmds[:5])

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات البحث في الأوامر وملف الأخطاء ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
