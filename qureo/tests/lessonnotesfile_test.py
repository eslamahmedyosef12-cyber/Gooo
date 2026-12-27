#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: ملاحظات الدروس كملف /lessonnotesfile (كوريو).

    python tests/lessonnotesfile_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-lf-")
os.environ["DB_PATH"] = str(Path(TMP) / "lf.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 399301


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "بسمة٣٩", "أولى ثانوي", "معهد", "01000000032")
    db.touch_student(A, "بسمة٣٩", "بسمة٣٩")

    path, info = plus.lesson_notes_file(A)
    check("مفيش ملاحظات", path is None and "مفيش ملاحظات" in info, info)
    path, info = plus.lesson_notes_file(A, "x")
    check("مستوى غلط", path is None and "رقم المستوى" in info, info)
    path, info = plus.lesson_notes_file(A, 99)
    check("بره المدى", path is None and "من ١" in info, info)

    plus._ensure_lesson_notes()
    plus._exec("INSERT OR REPLACE INTO px_lesson_notes(user_id, level, lesson, note) "
               "VALUES(?,?,?,?)", (A, 3, 2, "راجع المثال التاني"))
    plus._exec("INSERT OR REPLACE INTO px_lesson_notes(user_id, level, lesson, note) "
               "VALUES(?,?,?,?)", (A, 4, 1, "درس تاني خالص"))

    path, info = plus.lesson_notes_file(A)
    check("اتعمل ملف", path is not None and Path(path).exists(), (path, info))
    check("الاسم", info == "lesson_notes_all.txt", info)
    body = Path(path).read_text(encoding="utf-8")
    check("فيه العنوان", "كل المستويات" in body, body[:200])
    check("فيه المستوى", "— المستوى 3 —" in body, body[:400])
    check("فيه الملاحظة", "راجع المثال التاني" in body, body[:500])
    check("فيه التاني", "درس تاني خالص" in body, body[:600])

    path3, info3 = plus.lesson_notes_file(A, 3)
    body3 = Path(path3).read_text(encoding="utf-8")
    check("لمستوى واحد", info3 == "lesson_notes_3.txt", info3)
    check("فيه بتاع ٣", "راجع المثال التاني" in body3, body3[:300])
    check("مش فيه بتاع ٤", "درس تاني خالص" not in body3, body3[:400])

    path9, info9 = plus.lesson_notes_file(A, 9)
    check("مستوى فاضي", path9 is None and "مفيش ملاحظات" in info9, info9)

    h = plus.help_lines()
    check("الدليل فيه lessonnotesfile", "/lessonnotesfile" in h, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات ملاحظات-الدروس-كملف ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
