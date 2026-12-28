#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: التذكير اليومي المبني على البيانات /remindpreview (كوريو).

    python tests/remindpreview_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-rp-")
os.environ["DB_PATH"] = str(Path(TMP) / "rp.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 401901
B = 401902


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "جابر٦٧", "أولى ثانوي", "معهد", "01000000221")
    db.touch_student(A, "جابر٦٧", "جابر٦٧")
    db.register_user(B, "محمود٦٧", "أولى ثانوي", "معهد", "01000000222")

    # فاضي
    t = plus.daily_reminder_text(A)
    check("فيه العنوان", "وقت المذاكرة" in t, t[:200])
    check("فيه الدعوة", "تحدي اليوم" in t, t[:400])

    # بطاقات مستحقة
    plus._exec("INSERT OR REPLACE INTO px_srs(user_id,level,qidx,ease,interval_days,"
               "reps,lapses,due,last) VALUES(?,?,?,2.5,1,1,0,?,NULL)",
               (A, 1, 0, plus.today().isoformat()))
    t = plus.daily_reminder_text(A)
    check("فيه البطاقات", "بطاقة مستحقة" in t, t[:400])

    # هدف بطاقات
    plus.set_card_goal(A, 10)
    t = plus.daily_reminder_text(A)
    check("فيه هدف البطاقات", "هدف" in t or "بطاقات النهارده" in t, t[:500])

    # أخطاء مفتوحة
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered) "
               "VALUES(?,?,?,?,?)", (A, 1, 0, 2, 0))
    t = plus.daily_reminder_text(A)
    check("فيه الأخطاء", "أخطاء مفتوحة" in t, t[:600])

    # امتحان قريب
    plus.set_exam_date(A, (plus.today() + dt.timedelta(days=5)).isoformat())
    t = plus.daily_reminder_text(A)
    check("فيه الامتحان", "يوم للامتحان" in t, t[:700])

    # نوم
    plus.sleep_add(A, 6)
    plus.set_sleep_goal(A, 8)
    t = plus.daily_reminder_text(A)
    check("فيه النوم", "نومك" in t or "هدفك" in t, t[:800])

    # تذكير حقيقي (بنقفل الهدوء عشان الاختبار مايعتمدش على الساعة)
    plus.set_quiet(A, "off")
    plus.set_reminder_at(A, "00:01")
    out = plus.reminder_targets()
    mine = [x for x in out if x[0] == A]
    check("التذكير طلع", bool(mine), out)
    if mine:
        check("النص مبني على البيانات", "أخطاء مفتوحة" in mine[0][1], mine[0][1][:200])

    # حد تاني من غير بيانات
    t_b = plus.daily_reminder_text(B)
    check("حد تاني نص بسيط", "أخطاء مفتوحة" not in t_b, t_b[:400])

    h = plus.help_lines()
    check("الدليل فيه remindpreview", "/remindpreview" in h)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات التذكير-المبني-على-البيانات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
