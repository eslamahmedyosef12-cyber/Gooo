#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /revday (خطة مراجعة النهارده) + /parentexamweek (رسالة الأهل) — كوريو.

    python tests/revday_parentexamweek_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-rpw-")
os.environ["DB_PATH"] = str(Path(TMP) / "rpw.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 320501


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

    # ---------- ١) مفيش امتحان
    txt = plus.rev_day_text(U)
    check("مفيش امتحان: رسالة", "مفيش موعد امتحان" in txt, txt[:200])
    check("بتوجه لتحديد الموعد", "examdate" in txt, txt[:300])
    check("الخطة None", plus.rev_day_plan(U) is None, plus.rev_day_plan(U))

    txt = plus.parent_exam_week_text(U)
    check("الأهل: مفيش امتحانات", "مفيش امتحانات" in txt, txt[:200])

    # ---------- ٢) امتحان بعد ٣ أيام على مستوى ٣
    plus.set_level_exam(U, 3, (t + dt.timedelta(days=3)).isoformat())
    exams = plus.level_exams(U)
    check("الامتحان اتسجل", any(int(e["lv"]) == 3 for e in exams), exams)

    d = plus.rev_day_plan(U)
    check("الخطة اتبنت", d is not None and d["lv"] == 3, d)
    check("فاضل ٣ أيام", d["days"] == 3, d)
    check("فيها دروس لسه", any(x["cmd"] == "/next" for x in d["steps"]), d["steps"])
    check("مجموع الدقايق موجب", d["total_min"] > 0, d)

    txt = plus.rev_day_text(U)
    check("النص فيه المستوى", "مستوى 3" in txt, txt[:300])
    check("النص فيه فاضل", "فاضل 3 يوم" in txt, txt[:300])
    check("النص فيه الخطة", "خطتك" in txt, txt[:500])
    check("النص فيه الأوامر", "/next" in txt, txt[:600])

    # ---------- ٣) مع بطاقات وغلطات
    plus._ensure_attend()
    plus._exec("INSERT INTO px_srs(user_id,level,qidx,ease,interval_days,reps,lapses,due) "
               "VALUES(?,?,?,?,?,?,?,?)", (U, 3, 0, 2.5, 1, 1, 0, t.isoformat()))
    plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct) "
               "VALUES(?,?,?,?)", (U, 3, 1, 0))
    d = plus.rev_day_plan(U)
    check("بطاقة واحدة مستحقة", d["cards"] == 1, d)
    check("غلطة واحدة", d["wrongs"] == 1, d)
    check("٣ خطوات", len(d["steps"]) == 3, d["steps"])

    txt = plus.rev_day_text(U)
    check("النص فيه البطاقات", "بطاقات المراجعة" in txt, txt[:600])
    check("النص فيه الغلطات", "غلطات الكويز" in txt, txt[:600])
    check("النص فيه المجموع", "دقيقة" in txt, txt[:600])

    # ---------- ٤) رسالة الأهل
    txt = plus.parent_exam_week_text(U)
    check("الأهل: عدد الامتحانات", "<b>1</b> امتحان" in txt, txt[:300])
    check("الأهل: المستوى", "مستوى 3" in txt, txt[:400])
    check("الأهل: الدروس", "درس عليه" in txt or "الدروس خلصت" in txt, txt[:500])
    check("الأهل: نصيحة", "هدوء في البيت" in txt, txt[-400:])

    # ---------- ٥) امتحان بعيد مش في رسالة الأسبوع
    plus.set_level_exam(U, 4, (t + dt.timedelta(days=20)).isoformat())
    txt = plus.parent_exam_week_text(U)
    check("البعيد مش في الرسالة", "مستوى 4" not in txt, txt[:400])
    d = plus.rev_day_plan(U)
    check("الأقرب هو المختار", d["lv"] == 3, d)

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
