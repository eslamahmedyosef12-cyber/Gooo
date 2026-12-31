#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /studentgrade (صف الطالب) + /quizundo (مسح إجابة) — كوريو.

    python tests/studentgrade_quizundo_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-sgq-")
os.environ["DB_PATH"] = str(Path(TMP) / "sgq.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 260501


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()

    # ---------- ١) صف الطالب
    ok, msg = plus.student_grade("", "تالتة ثانوي")
    check("من غير آيدي مرفوض", ok is False, msg)
    ok, msg = plus.student_grade("999999", "تالتة ثانوي")
    check("طالب مش موجود مرفوض", ok is False, msg)
    check("الرسالة بتقول سجّله", "classaddstudent" in msg, msg)

    db.register_user(U, "يوسف إسلام", "تانية ثانوي", "معهد", "01000000001")
    db.touch_student(U, "يوسف إسلام", "يوسف إسلام")
    ok, msg = plus.student_grade(str(U), "")
    check("من غير صف مرفوض", ok is False, msg)
    ok, msg = plus.student_grade(str(U), "تالتة ثانوي")
    check("تعديل الصف نجح", ok is True, msg)
    check("الرسالة فيها الاسم", "يوسف إسلام" in msg, msg)
    check("الرسالة فيها الصف", "تالتة ثانوي" in msg, msg)
    row = plus._one("SELECT grade FROM registrations WHERE user_id=?", (U,))
    check("الصف اتسجل", row["grade"] == "تالتة ثانوي", row)

    # ---------- ٢) مسح إجابة كويز
    lv = 3
    quiz = plus.C.level(lv).get("quiz") or []
    check("المستوى فيه أسئلة", len(quiz) >= 2, len(quiz))
    plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct) "
               "VALUES(?,?,?,?)", (U, lv, 1, 0))
    n_before, ok_before = db.quiz_summary(U, lv)
    check("الإجابة مسجلة", n_before == 1 and ok_before == 0, (n_before, ok_before))

    ok, msg = plus.quiz_undo(U, str(lv), "2")
    check("المسح نجح", ok is True, msg)
    check("الرسالة فيها غلط", "غلط" in msg, msg)
    check("الرسالة فيها رقم السؤال", "سؤال 2" in msg, msg)
    n_after, ok_after = db.quiz_summary(U, lv)
    check("الإجابة اتشالت", n_after == 0 and ok_after == 0, (n_after, ok_after))

    ok, msg = plus.quiz_undo(U, str(lv), "2")
    check("مسح تاني مرفوض", ok is False, msg)
    check("الرسالة بتقول مش متسجل", "مش متسجل" in msg, msg)

    ok, msg = plus.quiz_undo(U, str(lv), "99")
    check("سؤال مش موجود مرفوض", ok is False, msg)
    ok, msg = plus.quiz_undo(U, "", "")
    check("من غير أرقام مرفوض", ok is False, msg)

    # ---------- ٣) إجابة صح كمان بتتشال
    plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct) "
               "VALUES(?,?,?,?)", (U, lv, 0, 1))
    ok, msg = plus.quiz_undo(U, str(lv), "1")
    check("مسح الإجابة الصح نجح", ok is True, msg)
    check("الرسالة فيها صح", "صح" in msg, msg)
    check("مفيش إجابات بعد المسح", db.quiz_summary(U, lv)[0] == 0, db.quiz_summary(U, lv))

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
