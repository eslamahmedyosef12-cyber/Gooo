#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: تمارين الدرس /exercises + أسئلة ناقصة /quizleft (كوريو).

    python tests/exercises_quizleft_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-eq-")
os.environ["DB_PATH"] = str(Path(TMP) / "eq.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402
from content import level as clevel  # noqa: E402

FAILS = []
A = 321001


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "دينا٢٢", "أولى ثانوي", "معهد", "01000000010")
    db.touch_student(A, "دينا٢٢", "دينا٢٢")

    # ---------- تمارين الدرس
    ls = None
    for i, lesson in enumerate(clevel(1)["lessons"], 1):
        if len([b for b in lesson["blocks"] if b.get("t") == "ex"]) >= 2:
            ls = i
            break
    check("فيه درس بتمارين", ls is not None, ls)
    idx = plus.ex_list(1, ls)
    txt, kb = plus.exercises_text(A, 1, ls)
    check("عنوان التمارين", "تمارين م1" in txt, txt[:200])
    check("فيه عدّاد", "خلصت <b>0</b> من <b>%d</b>" % len(idx) in txt, txt[:400])
    check("فيه زر الناقص", bool(kb) and any(b.callback_data.startswith("lx:1:%d:0" % ls)
                                           for row in kb.inline_keyboard for b in row), kb)

    db.mark_exercise(A, 1, ls, idx[0], "done")
    txt2, kb2 = plus.exercises_text(A, 1, ls)
    check("اتحسب خلص", "خلصت <b>1</b>" in txt2, txt2[:400])
    check("علامة صح", "✅" in txt2, txt2[:400])
    check("الزر على التاني", any(b.callback_data == "lx:1:%d:1" % ls
                                 for row in kb2.inline_keyboard for b in row), kb2)

    check("مدخلات غلط", "exercises 2 3" in plus.exercises_text(A, "x", "y")[0],
          plus.exercises_text(A, "x", "y")[0][:120])
    check("درس مش موجود", "مش موجود" in plus.exercises_text(A, 1, 999)[0],
          plus.exercises_text(A, 1, 999)[0][:120])

    # ---------- أسئلة ناقصة
    total = len(clevel(1)["quiz"])
    lvn, tot, got, missing = plus.quiz_left(A, 1)
    check("كل الأسئلة ناقصة", tot == total and got == 0 and len(missing) == total, (tot, got))
    check("الأرقام من ١", missing[:3] == [1, 2, 3], missing[:3])

    plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct,answered_at) "
               "VALUES(?,?,?,?,?)", (A, 1, 0, 1, "2026-12-20 10:00:00"))
    plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct,answered_at) "
               "VALUES(?,?,?,?,?)", (A, 1, 2, 0, "2026-12-20 10:05:00"))
    lvn, tot, got, missing = plus.quiz_left(A, 1)
    check("اتجاوب ٢", got == 2 and 1 not in missing and 3 not in missing, (got, missing[:5]))

    qt = plus.quiz_left_text(A, 1)
    check("عنوان الأسئلة", "أسئلة م1" in qt, qt[:200])
    check("فيه النسبة", "جاوبت <b>2</b> من <b>%d</b>" % total in qt, qt[:400])
    check("فيه الناقص", "الأسئلة الناقصة" in qt, qt[:500])

    # كل الأسئلة
    for i in range(total):
        plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct,answered_at) "
                   "VALUES(?,?,?,?,?)", (A, 1, i, 1, "2026-12-20 10:00:00"))
    qt2 = plus.quiz_left_text(A, 1)
    check("كل الأسئلة اتجاوبت", "جاوبت كل أسئلة المستوى" in qt2, qt2[:300])
    check("مستوى غلط", "مش موجود" in plus.quiz_left_text(A, 999), plus.quiz_left_text(A, 999)[:120])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات تمارين الدرس والأسئلة الناقصة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
