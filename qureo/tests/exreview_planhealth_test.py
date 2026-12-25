#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: تمارين محتاجة مراجعة /exreview + صحة خطة المراجعة /planhealth (كوريو).

    python tests/exreview_planhealth_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-ex-")
os.environ["DB_PATH"] = str(Path(TMP) / "ex.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 210401
B = 210402


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "نور"), (B, "سيف")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "0100000000%d" % (uid % 10))
        db.touch_student(uid, name, name)
    td = plus.today()

    # ---------- تمارين محتاجة مراجعة
    db.mark_exercise(A, 1, 2, 3, "review")
    db.mark_exercise(A, 1, 2, 4, "done")
    db.mark_exercise(A, 2, 1, 1, "review")
    check("تمرينين محتاجين مراجعة", plus.ex_review_count(A) == 2, plus.ex_review_count(A))
    rows = plus.ex_review_rows(A)
    check("صفّين في القائمة", len(rows) == 2, rows)
    check("فيه تمرين ٣ في م١", any(r["level"] == 1 and r["lesson"] == 2 and r["ex"] == 3
                                   for r in rows), rows)
    check("التمرين المحلول مش موجود", not any(r["ex"] == 4 for r in rows), rows)

    txt = plus.ex_review_text(A)
    check("النص فيه العدد", "2" in txt, txt[:300])
    check("النص فيه تمرين", "تمرين" in txt, txt[:400])
    check("النص فيه أقرب طريق", "drill" in txt, txt[:600])

    empty = plus.ex_review_text(B)
    check("من غير تمارين", "مفيش تمارين مفتوحة" in empty, empty[:200])

    # ---------- صحة خطة المراجعة
    plus.set_exam_date(A, (td + dt.timedelta(days=10)).isoformat())
    d = plus.plan_health(A)
    check("الخطة ١٠ أيام", d["days"] == 10, d["days"])
    check("يوم واحد عدّى", d["elapsed"] == 1, d["elapsed"])
    check("مفيش يوم متعلّم", d["finished"] == 0, d["finished"])
    check("متأخر يوم", d["behind"] == 1, d["behind"])
    check("الحالة متأخر", d["status"] == "behind", d["status"])
    check("فاضل ٩ أيام", d["left"] == 9, d["left"])

    txt = plus.plan_health_text(A)
    check("النص فيه متأخر", "متأخر" in txt, txt[:400])
    check("النص فيه الامتحان", (td + dt.timedelta(days=10)).isoformat() in txt, txt[:300])

    plus.examplan_done(A)
    d = plus.plan_health(A)
    check("يوم النهارده اتعلّم", d["finished"] == 1, d["finished"])
    check("بقى في الوقت", d["behind"] == 0, d["behind"])
    check("الحالة في الوقت", d["status"] in ("ontrack", "ahead"), d["status"])
    check("النهارده في الخطة", d["today_in"] is True, d["today_in"])
    check("النهارده متعلّم", d["today_done"] is True, d["today_done"])

    txt = plus.plan_health_text(A)
    check("النص فيه ماشي في وقتك", "ماشي في وقتك" in txt, txt[:500])
    check("النص فيه مهمة النهارده", "مهمة النهارده" in txt, txt[:600])

    d = plus.plan_health(B)
    check("من غير امتحان لسه فيه خطة", d["days"] >= 1, d["days"])
    check("من غير امتحان مفيش تاريخ", d["exam"] == "", d["exam"])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات التمارين وصحة الخطة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
