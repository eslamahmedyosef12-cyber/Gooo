#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: فحص البيانات /datacheck + تنضيفها /dataclean (كوريو).

    python tests/datacheck_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-dc-")
os.environ["DB_PATH"] = str(Path(TMP) / "dc.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 343001


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "أمينة٢٢", "أولى ثانوي", "معهد", "01000000012")
    db.touch_student(A, "أمينة٢٢", "أمينة٢٢")

    # ---------- نضيف
    check("بيانات نضيفة", "بياناتك نضيفة" in plus.data_check_text(A), plus.data_check_text(A)[:150])
    n, msg = plus.data_clean(A)
    check("مفيش حاجة تتشال", n == 0 and "مفيش حاجة" in msg, (n, msg))

    # ---------- نزرع صفوف قديمة
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
               "VALUES(?,?,?,?,?,?)", (A, 1, 0, 1, 0, "2026-12-20 10:00:00"))
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
               "VALUES(?,?,?,?,?,?)", (A, 1, 999, 1, 0, "2026-12-20 10:00:00"))
    plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct,answered_at) "
               "VALUES(?,?,?,?,?)", (A, 1, 0, 1, "2026-12-20 10:00:00"))
    plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct,answered_at) "
               "VALUES(?,?,?,?,?)", (A, 1, 999, 1, "2026-12-20 10:00:00"))
    plus._exec("INSERT OR REPLACE INTO lesson_progress(user_id,level,lesson,seen_at) "
               "VALUES(?,?,?,?)", (A, 1, 1, "2026-12-20 10:00:00"))
    plus._exec("INSERT OR REPLACE INTO lesson_progress(user_id,level,lesson,seen_at) "
               "VALUES(?,?,?,?)", (A, 1, 999, "2026-12-20 10:00:00"))
    ex_lesson = None
    for i in range(1, 20):
        if plus.ex_list(1, i):
            ex_lesson = i
            break
    valid_bi = plus.ex_list(1, ex_lesson)[0]
    db.mark_exercise(A, 1, ex_lesson, valid_bi, "done")
    db.mark_exercise(A, 1, ex_lesson, 9999, "done")

    issues = plus.data_issues(A)
    check("خطأ واحد في الأخطاء", len(issues["mistakes"]) == 1, issues["mistakes"])
    check("خطأ واحد في الأسئلة", len(issues["quiz"]) == 1, issues["quiz"])
    check("خطأ واحد في الدروس", len(issues["lessons"]) == 1, issues["lessons"])
    check("خطأ واحد في التمارين", len(issues["exercise"]) == 1, issues["exercise"])
    check("الإجمالي", plus.data_issues_total(issues) == 4, plus.data_issues_total(issues))

    txt = plus.data_check_text(A)
    check("عنوان الفحص", "فحص بياناتك" in txt, txt[:200])
    check("فيه العدد", "4" in txt, txt[:300])
    check("فيه التنضيف", "/dataclean" in txt, txt[:500])

    # ---------- التنضيف
    n, msg = plus.data_clean(A)
    check("اتشال ٤", n == 4, (n, msg))
    check("رسالة التنضيف", "اتشال" in msg, msg)
    issues2 = plus.data_issues(A)
    check("بقى نضيف", plus.data_issues_total(issues2) == 0, issues2)
    check("النص بقى نضيف", "بياناتك نضيفة" in plus.data_check_text(A),
          plus.data_check_text(A)[:150])

    # الصفوف الصح لسه موجودة
    row = plus._one("SELECT COUNT(*) n FROM mistakes WHERE user_id=?", (A,))
    check("الأخطاء الصح فضلت", int(row["n"]) == 1, row)
    row2 = plus._one("SELECT COUNT(*) n FROM quiz_answers WHERE user_id=?", (A,))
    check("الإجابات الصح فضلت", int(row2["n"]) == 1, row2)
    row3 = plus._one("SELECT COUNT(*) n FROM lesson_progress WHERE user_id=?", (A,))
    check("الدروس الصح فضلت", int(row3["n"]) == 1, row3)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات فحص البيانات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
