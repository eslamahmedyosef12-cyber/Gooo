#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: هدف النوم /sleepgoal + متوسط النوم في تقرير الأسبوع (كوريو).

    python tests/sleepgoal_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-sg-")
os.environ["DB_PATH"] = str(Path(TMP) / "sg.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 400701
B = 400702


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "وائل٥٥", "أولى ثانوي", "معهد", "01000000111")
    db.touch_student(A, "وائل٥٥", "وائل٥٥")
    db.register_user(B, "شادي٥٥", "أولى ثانوي", "معهد", "01000000112")

    # الافتراضي ٨
    check("افتراضي ٨", plus.sleep_goal(A) == 8.0, plus.sleep_goal(A))
    check("مفيش سطر", plus.sleep_goal_line(A) == "", plus.sleep_goal_line(A))

    ok, msg = plus.set_sleep_goal(A, 7.5)
    check("اتحدد", ok and plus.sleep_goal(A) == 7.5, msg)
    check("حد تاني لسه ٨", plus.sleep_goal(B) == 8.0)
    check("حروف مرفوضة", plus.set_sleep_goal(A, "س")[0] is False)
    check("سالب مرفوض", plus.set_sleep_goal(A, -1)[0] is False)
    check("١٥ ساعة مرفوض", plus.set_sleep_goal(A, 15)[0] is False)

    # نوم أقل من الهدف
    plus.sleep_add(A, 6)
    line = plus.sleep_goal_line(A)
    check("أقل من الهدف", "أقل من هدفك" in line, line)

    # فوق الهدف
    y = (plus.today() - dt.timedelta(days=1)).isoformat()
    plus.sleep_add(A, 9, day=y)
    line = plus.sleep_goal_line(A)
    check("قريب من الهدف", "عند هدفك" in line or "فوق هدفك" in line, line)

    # في اتجاه النوم
    t = plus.sleep_trend_text(A)
    check("سطر الهدف في الاتجاه", "هدفك" in t, t[:700])

    # رسالة التسجيل بتستخدم الهدف
    ok, msg = plus.sleep_add(A, 7)
    check("الرسالة فيها الهدف", "7.5" in msg or "هدفك" in msg, msg)

    # تقرير الأسبوع
    wk = plus.week_text(A)
    check("تقرير الأسبوع فيه النوم", "متوسط نومك" in wk, wk[:900])
    wb = plus.week_text(B)
    check("حد تاني مفيش", "متوسط نومك" not in wb, wb[:600])

    # صفر يرجّع الافتراضي
    ok, msg = plus.set_sleep_goal(A, 0)
    check("صفر", ok and plus.sleep_goal(A) == 0.0, msg)

    h = plus.help_lines()
    check("الدليل فيه sleepgoal", "/sleepgoal" in h)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات هدف-النوم ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
