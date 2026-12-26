#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: خطة المستوى /levelplan + عدّاد الامتحان في /examday (كوريو).

    python tests/levelplan_examday_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-lp-")
os.environ["DB_PATH"] = str(Path(TMP) / "lp.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 229001


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "ياسمين١٩", "أولى ثانوي", "معهد", "01000000001")
    db.touch_student(A, "ياسمين١٩", "ياسمين١٩")

    # ---------- levelplan
    txt = plus.level_plan_text(A, "abc")
    check("مستوى مش رقم", "/levelplan" in txt, txt[:120])
    txt = plus.level_plan_text(A, "999")
    check("مستوى بره المدى", "/levelplan" in txt, txt[:120])

    d = plus.level_plan(A, 1)
    check("فيه دروس", d and d["total"] > 0, d)
    check("ولا واحد خلص", d["done"] == 0 and d["left"] == d["total"], d)
    check("مفيش موعد", d["days"] is None, d)
    check("مفيش معدل", d["per_day"] is None, d)
    txt = plus.level_plan_text(A, "1")
    check("النص بيقول حدد موعد", "/examdate 1" in txt, txt[:400])

    # بموعد
    plus.set_level_exam(A, "1", (plus.today() + dt.timedelta(days=10)).isoformat())
    d = plus.level_plan(A, 1)
    check("الموعد ظهر", d["days"] == 10, d)
    check("المعدل محسوب", d["per_day"] and d["per_day"] >= 1, d)
    txt = plus.level_plan_text(A, "1")
    check("النص فيه فاضل", "فاضل" in txt and "10" in txt, txt[:400])
    check("النص فيه محتاج", "محتاج" in txt, txt[:500])

    # خلص شوية
    plus._exec("INSERT OR REPLACE INTO lesson_progress(user_id,level,lesson,seen_at) "
               "VALUES(?,?,?,?)", (A, 1, 1, plus.now().strftime("%Y-%m-%d %H:%M:%S")))
    d = plus.level_plan(A, 1)
    check("اتحسب خلص", d["done"] == 1 and d["left"] == d["total"] - 1, d)
    check("اللي بعده في القائمة", d["next"][0]["n"] == 2, d["next"])

    # امتحان النهارده
    plus.set_level_exam(A, "1", plus.today())
    txt = plus.level_plan_text(A, "1")
    check("النص بيقول النهارده", "النهارده" in txt, txt[:500])

    # الموعد فات
    plus.set_level_exam(A, "1", (plus.today() - dt.timedelta(days=4)).isoformat())
    txt = plus.level_plan_text(A, "1")
    check("النص بيقول عدّى", "عدّى" in txt, txt[:500])

    # ---------- examday مع العدّاد
    plus.set_level_exam(A, "1", (plus.today() + dt.timedelta(days=7)).isoformat())
    txt = plus.exam_day_text(A, "1")
    check("examday فيه العدّاد", "فاضل" in txt and "7" in txt, txt[:300])
    plus.set_level_exam(A, "1", plus.today())
    txt = plus.exam_day_text(A, "1")
    check("examday بيقول النهارده", "النهارده" in txt, txt[:300])

    # ---------- الأوامر متسجلة
    src = (ROOT / "plus.py").read_text(encoding="utf-8")
    check("أمر /levelplan متسجل", 'CommandHandler("levelplan"' in src)
    check("examday بيقرا مواعيد المستويات", "level_exams(uid)" in src)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات خطة المستوى وعدّاد الامتحان ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
