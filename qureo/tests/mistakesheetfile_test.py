#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: ورقة أخطاء المستوى كملف /mistakesheetfile (كوريو).

    python tests/mistakesheetfile_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-mf-")
os.environ["DB_PATH"] = str(Path(TMP) / "mf.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 399201


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "أسماء٣٨", "أولى ثانوي", "معهد", "01000000031")
    db.touch_student(A, "أسماء٣٨", "أسماء٣٨")

    # ---------- مستوى فاضي
    path, info = plus.mistakes_sheet_file(A, 3)
    check("مفيش أخطاء", path is None and "مفيش أخطاء" in info, info)
    path, info = plus.mistakes_sheet_file(A, "x")
    check("مستوى غلط", path is None and "رقم المستوى" in info, info)
    path, info = plus.mistakes_sheet_file(A, 99)
    check("مستوى بره المدى", path is None and "من ١" in info, info)

    # ---------- أخطاء
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered) "
               "VALUES(?,?,?,?,?)", (A, 3, 0, 3, 0))
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered) "
               "VALUES(?,?,?,?,?)", (A, 3, 4, 1, 1))
    plus.set_mistake_reason(A, 3, 0, "نسيان")
    plus._ensure_mistake_note_col()
    plus._exec("UPDATE mistakes SET note=? WHERE user_id=? AND level=? AND qidx=?",
               ("راجع الخطوة ٢", A, 3, 0))

    path, info = plus.mistakes_sheet_file(A, 3)
    check("اتعمل ملف", path is not None and Path(path).exists(), (path, info))
    check("الاسم", info == "mistakes_3.txt", info)
    body = Path(path).read_text(encoding="utf-8")
    check("فيه العنوان", "ورقة أخطاء المستوى 3" in body, body[:200])
    check("فيه العد", "مفتوح: 1 من 2" in body, body[:300])
    check("فيه السؤال الأول", "#1" in body, body[:500])
    check("فيه السبب", "السبب: نسيان" in body, body[:600])
    check("فيه الملاحظة", "ملاحظتك: راجع الخطوة ٢" in body, body[:700])
    check("فيه المقفول", "اتقفلت" in body, body[:800])
    check("فيه المفتوح", "لسه مفتوحة" in body, body[:800])

    # مستوى تاني متأثرش
    path5, info5 = plus.mistakes_sheet_file(A, 5)
    check("مستوى ٥ فاضي", path5 is None and "مفيش أخطاء" in info5, info5)

    # ---------- الدليل
    h = plus.help_lines()
    check("الدليل فيه mistakesheetfile", "/mistakesheetfile" in h, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات ورقة-الأخطاء-كملف ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
