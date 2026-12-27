#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: إقفال تمارين المراجعة /exreviewdone و /exreviewclear (كوريو).

    python tests/exreview_close_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-xr-")
os.environ["DB_PATH"] = str(Path(TMP) / "xr.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 398701


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def add_mark(lv, ls, ex, mark="review"):
    plus._exec("INSERT OR REPLACE INTO exercise_marks(user_id, level, lesson, ex_index, mark) "
               "VALUES(?,?,?,?,?)", (A, lv, ls, ex, mark))


def marks():
    return plus._all("SELECT level, lesson, ex_index FROM exercise_marks WHERE user_id=?", (A,))


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "سارة٣١", "أولى ثانوي", "معهد", "01000000027")
    db.touch_student(A, "سارة٣١", "سارة٣١")

    # ---------- إقفال تمرين
    ok, msg = plus.ex_review_done(A, 3, 2, 1)
    check("مفيش علامة", ok is False and "مش معلّم" in msg, msg)
    ok, msg = plus.ex_review_done(A, "x", 2, 1)
    check("مدخلات غلط", ok is False and "المستوى والدرس" in msg, msg)

    add_mark(3, 2, 1)
    add_mark(3, 2, 4)
    add_mark(4, 1, 2)
    check("٣ علامات", len(marks()) == 3, marks())
    check("العد ٣", plus.ex_review_count(A) == 3, plus.ex_review_count(A))

    ok, msg = plus.ex_review_done(A, 3, 2, 1)
    check("اتقفل", ok is True and "خلصت مراجعة" in msg, msg)
    check("فاضل ٢", "فاضل <b>2</b>" in msg, msg)
    check("اتشال من الداتا", len(marks()) == 2, marks())

    ok, msg = plus.ex_review_done(A, 3, 2, 1)
    check("مش هيتقفل تاني", ok is False, msg)

    # علامة مش review متتقفلش
    add_mark(5, 1, 1, mark="done")
    ok, msg = plus.ex_review_done(A, 5, 1, 1)
    check("مش علامة مراجعة", ok is False and "مش معلّم" in msg, msg)

    # ---------- تفريغ مستوى
    ok, msg = plus.ex_review_clear(A, 9)
    check("مستوى فاضي", ok is False and "مفيش تمارين" in msg, msg)
    ok, msg = plus.ex_review_clear(A, 3)
    check("تأكيد مطلوب", ok is False and "exreviewclear 3 yes" in msg, msg)
    check("لسه موجودين", plus.ex_review_count(A) == 2, plus.ex_review_count(A))

    ok, msg = plus.ex_review_clear(A, 3, "yes")
    check("اتفضى المستوى", ok is True and "1</b> تمرين" in msg, msg)
    check("فاضل بره المستوى", plus.ex_review_count(A) == 1, plus.ex_review_count(A))

    # آخر تمرين يتقفل → رسالة القايمة فاضية
    ok, msg = plus.ex_review_done(A, 4, 1, 2)
    check("القايمة فاضية", ok is True and "فاضية" in msg, msg)

    # ---------- الدليل
    h = plus.help_lines()
    check("الدليل فيه exreviewdone", "/exreviewdone" in h, "")
    check("الدليل فيه exreviewclear", "/exreviewclear" in h, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات إقفال تمارين المراجعة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
