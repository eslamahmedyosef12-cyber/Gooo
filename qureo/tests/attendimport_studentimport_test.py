#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /attendimport (حضور دفعة) + /studentimport (تسجيل دفعة) — كوريو.

    python tests/attendimport_studentimport_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-asi-")
os.environ["DB_PATH"] = str(Path(TMP) / "asi.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 340501
B = 340502


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()

    # ---------- ١) تسجيل طلاب دفعة واحدة
    ok, msg = plus.student_import("")
    check("نص فاضي مرفوض", ok is False, msg)
    ok, msg = plus.student_import("من غير نقطتين")
    check("سطر غلط مرفوض", ok is False, msg)
    check("الرسالة فيها الشكل", "123:يوسف" in msg, msg)

    ok, msg = plus.student_import("%d:يوسف | %d:مريم" % (A, B))
    check("طالبين اتسجلوا", ok is True and "<b>2</b>" in msg, msg)
    check("يوسف موجود", (db.get_student(A) or {}).get("full_name") == "يوسف",
          db.get_student(A))
    check("مريم موجودة", (db.get_student(B) or {}).get("full_name") == "مريم",
          db.get_student(B))

    ok, msg = plus.student_import("%d:يوسف إسلام | جديد:12" % A)
    check("التحديث بيتحسب", ok is True and "اتحدّث: <b>1</b>" in msg, msg)
    check("الاسم اتحدّث", (db.get_student(A) or {}).get("full_name") == "يوسف إسلام",
          db.get_student(A))
    ok, msg = plus.student_import("abc:اسم")
    check("آيدي مش رقم مرفوض", ok is False, msg)

    # ---------- ٢) الحضور دفعة واحدة
    ok, msg = plus.attend_import("1234", str(A))
    check("من غير حصة مرفوض", ok is False, msg)
    ok, msg = plus.attend_start(15)
    check("الحصة بدأت", ok is True, msg)
    st = plus.attend_state()
    code = str(st["code"])
    session = str(st["session"])

    ok, msg = plus.attend_import("", str(A))
    check("من غير كود مرفوض", ok is False, msg)
    ok, msg = plus.attend_import("9999", str(A))
    check("كود غلط مرفوض", ok is False, msg)

    ok, msg = plus.attend_import(code, "%d %d" % (A, B))
    check("حضور طالبين اتسجل", ok is True and "<b>2</b>" in msg, msg)
    rows = plus.attend_rows(session)
    check("حاضرين ٢", len(rows) == 2, rows)

    ok, msg = plus.attend_import(code, "%d,999999" % A)
    check("المتسجل بيتخطى والمجهول بيتذكر", ok is False or "كان متسجل" in msg, msg)

    ok, msg = plus.attend_import(code, "999998 999999")
    check("آيديهات مجهولة مرفوضة", ok is False, msg)
    check("الرسالة بتوجه للتسجيل", "studentimport" in msg, msg)

    ok, msg = plus.attend_import(code, "%d" % 340599)
    check("طالب مش موجود لوحده مرفوض", ok is False, msg)

    # ---------- ٣) طالب جديد بعد التسجيل
    C = 340503
    plus.student_import("%d:سلمى" % C)
    ok, msg = plus.attend_import(code, "%d" % C)
    check("الطالب الجديد اتسجل حضوره", ok is True and "<b>1</b>" in msg, msg)
    check("بقى ٣ حاضرين", len(plus.attend_rows(session)) == 3, plus.attend_rows(session))

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
