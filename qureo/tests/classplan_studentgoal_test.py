#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /classplan (خطة الحصص) + /studentgoal (هدف المستوى) — كوريو.

    python tests/classplan_studentgoal_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-csg-")
os.environ["DB_PATH"] = str(Path(TMP) / "csg.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 290501


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "يوسف", "تالتة ثانوي", "معهد", "01000000001")
    db.touch_student(U, "يوسف", "يوسف")
    t = plus.today()

    # ---------- ١) خطة الحصص
    txt = plus.classplan_text()
    check("الخطة فاضية", "مفيش حصص متخططة" in txt, txt[:200])

    ok, msg = plus.classplan_add("2027-13-45", "مراجعة")
    check("تاريخ غلط مرفوض", ok is False, msg)
    ok, msg = plus.classplan_add(t.isoformat(), "مر")
    check("نص قصير مرفوض", ok is False, msg)

    ok, msg = plus.classplan_add(t.isoformat(), "مراجعة الوحدة ٢")
    check("إضافة النهارده", ok is True and "النهارده" in msg, msg)
    ok, msg = plus.classplan_add("tomorrow", "حل تمارين الوحدة ٣")
    check("إضافة بكرة", ok is True and "بكرة" in msg, msg)
    far = (t + dt.timedelta(days=5)).isoformat()
    ok, msg = plus.classplan_add(far, "امتحان تجريبي")
    check("إضافة بعد ٥ أيام", ok is True and "فاضل 5 يوم" in msg, msg)

    rows = plus.classplan_rows()
    check("٣ حصص في الخطة", len(rows) == 3, rows)
    check("مرتبين بالتاريخ", [r["d"] for r in rows] == sorted(r["d"] for r in rows), rows)

    txt = plus.classplan_text()
    check("النص فيه الترقيم", "1." in txt and "3." in txt, txt[:400])
    check("النص فيه النص", "مراجعة الوحدة ٢" in txt, txt[:400])
    check("النص فيه فاضل", "فاضل 5 يوم" in txt, txt[:500])

    ok, msg = plus.classplan_del("1")
    check("المسح نجح", ok is True, msg)
    check("بقى حصتين", len(plus.classplan_rows()) == 2, plus.classplan_rows())
    ok, msg = plus.classplan_del("9")
    check("رقم كبير مرفوض", ok is False, msg)
    ok, msg = plus.classplan_del("")
    check("من غير رقم مرفوض", ok is False, msg)

    # ---------- ٢) هدف الطالب
    db.set_position(U, 2, 1)
    lv, d = plus.student_goal_get(U)
    check("مفيش هدف مبدئيًا", lv is None and d is None, (lv, d))
    txt = plus.student_goal_text(U)
    check("النص فيه مستواك الحالي", "مستوى 2" in txt, txt[:300])
    check("النص بيطلب تحديد هدف", "studentgoal" in txt, txt[:300])

    ok, msg = plus.student_goal_set(U, "1", "2027-06-01")
    check("هدف أقل من مستواك مرفوض", ok is False, msg)
    ok, msg = plus.student_goal_set(U, "5", "2020-01-01")
    check("تاريخ فات مرفوض", ok is False, msg)
    ok, msg = plus.student_goal_set(U, "abc", "2027-06-01")
    check("مستوى مش رقم مرفوض", ok is False, msg)

    deadline = (t + dt.timedelta(days=28)).isoformat()
    ok, msg = plus.student_goal_set(U, "6", deadline)
    check("الهدف اتحدد", ok is True, msg)
    check("الرسالة فيها المستوى", "مستوى 6" in msg, msg)
    check("الرسالة فيها ٤ مستويات", "4 مستوى" in msg, msg)

    lv, d = plus.student_goal_get(U)
    check("الهدف محفوظ", lv == 6 and d.isoformat() == deadline, (lv, d))

    txt = plus.student_goal_text(U)
    check("النص فيه الهدف", "مستوى 6" in txt, txt[:400])
    check("النص فيه فاضل", "فاضل <b>4</b> مستوى" in txt, txt[:500])
    check("النص فيه المعدل الأسبوعي", "في الأسبوع" in txt, txt[:600])

    # ---------- ٣) هدف اتعدى
    db.set_position(U, 7, 1)
    txt = plus.student_goal_text(U)
    check("وصلت الهدف", "وصلت هدفك" in txt, txt[:400])

    # ---------- ٤) هدف فات موعده
    ok, msg = plus.student_goal_set(U, "9", (t + dt.timedelta(days=2)).isoformat())
    check("هدف جديد اتحدد", ok is True, msg)
    plus.meta_set("goaldeadline:%d" % U, (t - dt.timedelta(days=3)).isoformat())
    txt = plus.student_goal_text(U)
    check("فات موعده", "الموعد فات" in txt, txt[:400])

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
