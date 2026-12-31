#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /attendfix + /attendadd (تصحيح الحضور يدويًا) — كوريو.

    python tests/attendfix_attendadd_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-af-")
os.environ["DB_PATH"] = str(Path(TMP) / "af.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 280501
B = 280502


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "يوسف"), (B, "مريم")):
        db.register_user(uid, name, "تالتة ثانوي", "معهد", "0100000000%d" % (uid % 10))
        db.touch_student(uid, name, name)

    # ---------- ١) مفيش حصة
    ok, msg = plus.attend_fix(str(A))
    check("من غير حصة: إصلاح مرفوض", ok is False, msg)
    ok, msg = plus.attend_add(str(A))
    check("من غير حصة: إضافة مرفوضة", ok is False, msg)
    check("الرسالة بتقول ابدأ الحصة", "attend" in msg, msg)

    # ---------- ٢) حصة مفتوحة
    ok, msg = plus.attend_start(15)
    check("الحصة بدأت", ok is True, msg)
    st = plus.attend_state()
    code = str(st.get("code"))
    session = str(st.get("session"))

    ok, msg = plus.attend_fix(str(A))
    check("إصلاح لطالب مش حاضر مرفوض", ok is False, msg)
    check("الرسالة واضحة", "مش متسجل" in msg, msg)

    ok, msg = plus.attend_add(str(A), code)
    check("إضافة حضور نجحت", ok is True, msg)
    check("الرسالة فيها الاسم", "يوسف" in msg, msg)
    check("الحاضر بقى ١", plus.attend_rows(session) and len(plus.attend_rows(session)) == 1,
          plus.attend_rows(session))

    ok, msg = plus.attend_add(str(A), code)
    check("إضافة تانية مرفوضة", ok is False, msg)
    check("الرسالة بتقول متسجل", "متسجل" in msg, msg)

    ok, msg = plus.attend_add(str(A), "0000")
    check("كود غلط مرفوض", ok is False, msg)
    ok, msg = plus.attend_add("abc", code)
    check("آيدي غلط مرفوض", ok is False, msg)
    ok, msg = plus.attend_add("999999", code)
    check("طالب مش موجود مرفوض", ok is False, msg)

    # ---------- ٣) الإصلاح
    ok, msg = plus.attend_fix(str(A), code)
    check("الإصلاح نجح", ok is True, msg)
    check("الرسالة فيها الاسم", "يوسف" in msg, msg)
    check("مفيش حاضرين", len(plus.attend_rows(session)) == 0, plus.attend_rows(session))

    ok, msg = plus.attend_fix(str(A), code)
    check("إصلاح تاني مرفوض", ok is False, msg)
    ok, msg = plus.attend_fix(str(A), "9999")
    check("كود غلط في الإصلاح مرفوض", ok is False, msg)

    # ---------- ٤) التسجيل العادي لسه شغال
    ok, msg = plus.attend_mark(B, code)
    check("الطالب بيسجل بنفسه", ok is True, msg)
    rows = plus.attend_rows(session)
    check("حاضر واحد", len(rows) == 1 and rows[0]["uid"] == B, rows)
    ok, msg = plus.attend_add(str(A), code)
    check("إضافة تالتة نجحت", ok is True, msg)
    check("بقى حاضرين", len(plus.attend_rows(session)) == 2, plus.attend_rows(session))

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
