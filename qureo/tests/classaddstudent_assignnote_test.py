#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /classaddstudent (تسجيل طالب) + /assignnote (ملاحظة واجب) — كوريو.

    python tests/classaddstudent_assignnote_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-cas-")
os.environ["DB_PATH"] = str(Path(TMP) / "cas.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 250501


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()

    # ---------- ١) تسجيل طالب
    ok, msg = plus.class_add_student("", "يوسف")
    check("من غير آيدي مرفوض", ok is False, msg)
    ok, msg = plus.class_add_student("abc", "يوسف")
    check("آيدي مش رقم مرفوض", ok is False, msg)
    ok, msg = plus.class_add_student(str(U), "")
    check("من غير اسم مرفوض", ok is False, msg)
    check("مفيش طالب اتسجل بالغلط", db.get_student(U) is None, db.get_student(U))

    ok, msg = plus.class_add_student(str(U), "يوسف إسلام", "تالتة ثانوي")
    check("التسجيل نجح", ok is True, msg)
    check("الرسالة فيها الاسم", "يوسف إسلام" in msg, msg)
    check("الرسالة فيها الآيدي", str(U) in msg, msg)
    st = db.get_student(U)
    check("الطالب موجود", st is not None and st["full_name"] == "يوسف إسلام", st)
    reg = plus._one("SELECT name, grade FROM registrations WHERE user_id=?", (U,))
    check("التسجيل فيه الصف", reg is not None and reg["grade"] == "تالتة ثانوي", reg)
    check("الطالب بيظهر في توزيع الفصل",
          any(r["level"] == 1 for r in plus.class_levels()), plus.class_levels())

    ok, msg = plus.class_add_student(str(U), "يوسف إسلام ٢", "")
    check("تاني مرة بيحدّث", ok is True and "اتحدّثت" in msg, msg)
    st = db.get_student(U)
    check("الاسم اتحدّث", st["full_name"] == "يوسف إسلام ٢", st)

    # ---------- ٢) ملاحظة واجب
    a, _ = plus.create_assignment(3, 1, 4, note="قديمة")
    check("الواجب اتكريت", a is not None, a)
    ok, msg = plus.assign_note("1", "ركّز على الأمثلة")
    check("تعديل الملاحظة نجح", ok is True, msg)
    check("الرسالة فيها النص", "ركّز على الأمثلة" in msg, msg)
    row = plus._one("SELECT note FROM px_assignments WHERE id=?", (int(a),))
    check("الملاحظة اتسجلت", str(row["note"]) == "ركّز على الأمثلة", row)

    ok, msg = plus.assign_note("1", "")
    check("شيل الملاحظة نجح", ok is True, msg)
    row = plus._one("SELECT note FROM px_assignments WHERE id=?", (int(a),))
    check("الملاحظة اتشالت", str(row["note"] or "") == "", row)

    ok, msg = plus.assign_note("9", "نص")
    check("رقم كبير مرفوض", ok is False, msg)
    ok, msg = plus.assign_note("", "نص")
    check("من غير رقم مرفوض", ok is False, msg)

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
