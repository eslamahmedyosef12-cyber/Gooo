#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: دقة حسب نوع السؤال /typeacc + تغطية المستوى /coverage (كوريو).

    python tests/typeacc_coverage_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-tc-")
os.environ["DB_PATH"] = str(Path(TMP) / "tc.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402
from content import level as clevel  # noqa: E402

FAILS = []
A = 299001


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "جميلة٢٢", "أولى ثانوي", "معهد", "01000000008")
    db.touch_student(A, "جمال٢٢", "جمال٢٢")

    quiz = clevel(1)["quiz"]
    mcq_idx = [i for i, q in enumerate(quiz) if q.get("t") == "mcq"]
    code_idx = [i for i, q in enumerate(quiz) if q.get("t") == "code"]
    check("فيه النوعين", bool(mcq_idx) and bool(code_idx), (mcq_idx, code_idx))

    # ---------- فاضي
    check("دقة فاضية", "لسه مفيش إجابات" in plus.type_accuracy_text(A),
          plus.type_accuracy_text(A)[:150])
    check("تغطية فاضية", "تغطيتك لمستوى 1" in plus.coverage_text(A, 1),
          plus.coverage_text(A, 1)[:150])

    # ---------- نزرع إجابات
    plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct,answered_at) "
               "VALUES(?,?,?,?,?)", (A, 1, mcq_idx[0], 1, "2026-12-20 10:00:00"))
    plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct,answered_at) "
               "VALUES(?,?,?,?,?)", (A, 1, code_idx[0], 0, "2026-12-20 10:05:00"))
    plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct,answered_at) "
               "VALUES(?,?,?,?,?)", (A, 1, mcq_idx[-1], 1, "2026-12-20 10:10:00"))

    d = plus.type_accuracy(A)
    check("اختيار", d["mcq"] == [2, 2], d)
    check("كود", d["code"] == [1, 0], d)

    txt = plus.type_accuracy_text(A)
    check("عنوان النوع", "دقتك حسب نوع السؤال" in txt, txt[:200])
    check("فيه الاختيار", "اختيار من متعدد" in txt and "100%" in txt, txt[:400])
    check("فيه الكود", "أسئلة كود" in txt and "0%" in txt, txt[:500])
    check("فيه النصيحة", "أسئلة الكود أضعف" in txt, txt[:700])

    # ---------- التغطية
    c = plus.coverage_stats(A, 1)
    check("أسئلة متجاوبة", c["q_answered"] == 3 and c["q_total"] == len(quiz), c)
    check("دروس صفر", c["opened"] == 0 and c["lessons"] > 0, c)
    check("تغطية محسوبة", 0 < c["score"] < 100, c["score"])

    ctxt = plus.coverage_text(A, 1)
    check("عنوان التغطية", "تغطيتك لمستوى 1" in ctxt, ctxt[:200])
    check("فيه الدروس", "دروس:" in ctxt, ctxt[:400])
    check("فيه التمارين", "تمارين:" in ctxt, ctxt[:500])
    check("فيه الأسئلة", "أسئلة:" in ctxt, ctxt[:600])
    check("فيه أضعف جزء", "أضعف جزء" in ctxt, ctxt[:800])
    check("مستوى غلط", "مش موجود" in plus.coverage_text(A, 999), plus.coverage_text(A, 999)[:120])

    # ---------- لما يغطي أكتر الرقم يزيد
    for i in range(1, len(clevel(1)["lessons"]) + 1):
        plus._exec("INSERT OR REPLACE INTO lesson_progress(user_id,level,lesson,seen_at) "
                   "VALUES(?,?,?,?)", (A, 1, i, "2026-12-20 09:00:00"))
    for j in plus.ex_list(1, 1):
        db.mark_exercise(A, 1, 1, j, "done")
    c2 = plus.coverage_stats(A, 1)
    check("التغطية زادت", c2["score"] > c["score"], (c["score"], c2["score"]))
    check("الدروس كلها", c2["opened"] == c2["lessons"], c2)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات دقة النوع وتغطية المستوى ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
