#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /revweek (مراجعة الأسبوع) + /examtips (نصايح الامتحان) — كوريو.

    python tests/revweek_examtips_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-rwt-")
os.environ["DB_PATH"] = str(Path(TMP) / "rwt.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 330501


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

    # ---------- ١) مفيش امتحانات
    txt = plus.rev_week_text(U)
    check("مفيش امتحانات", "مفيش امتحانات" in txt, txt[:200])
    check("أرجع فاضي", plus.rev_week_rows(U) == [], plus.rev_week_rows(U))
    txt = plus.exam_tips_text(U)
    check("نصايح: مفيش امتحان", "مفيش امتحان" in txt, txt[:200])

    # ---------- ٢) امتحانين قريبين وواحد بعيد
    plus.set_level_exam(U, 3, (t + dt.timedelta(days=2)).isoformat())
    plus.set_level_exam(U, 4, (t + dt.timedelta(days=5)).isoformat())
    plus.set_level_exam(U, 5, (t + dt.timedelta(days=20)).isoformat())
    rows = plus.rev_week_rows(U)
    check("امتحانين في الأسبوع", len(rows) == 2, rows)
    check("الأقرب الأول", rows[0]["lv"] == 3 and rows[0]["days"] == 2, rows[0])
    check("التاني بعد ٥ أيام", rows[1]["days"] == 5, rows[1])

    txt = plus.rev_week_text(U)
    check("النص فيه العدد", "<b>2</b> امتحان" in txt, txt[:300])
    check("النص فيه المستوى ٣", "مستوى 3" in txt, txt[:400])
    check("النص فيه دروس", "درس" in txt, txt[:600])
    check("النص فيه revday", "revday" in txt, txt[-300:])
    check("البعيد مش موجود", "مستوى 5" not in txt, txt[:600])

    # ---------- ٣) النصايح
    txt = plus.exam_tips_text(U)
    check("النصايح: المستوى", "مستوى 3" in txt, txt[:300])
    check("النصايح: الميعاد ناقص", "examtime" in txt, txt[:500])
    check("النصايح: المكان ناقص", "examplace" in txt, txt[:500])
    check("النصايح: الشنطة", "الشنطة" in txt, txt[:700])

    # ---------- ٤) بعد ما يظبط الميعاد والمكان والشنطة
    plus.set_exam_time(U, 3, "09:00")
    plus.set_exam_place(U, 3, "قاعة 5")
    plus.kit_done_all(U)
    txt = plus.exam_tips_text(U)
    check("الشيء بقت كاملة", "الشنطة كاملة" in txt, txt[:700])
    check("الميعاد مش في النصايح", "examtime" not in txt, txt[:700])
    check("المكان مش في النصايح", "examplace" not in txt, txt[:700])

    # ---------- ٥) غلطات وبطاقات
    plus._ensure_attend()
    plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct) "
               "VALUES(?,?,?,?)", (U, 3, 1, 0))
    plus._exec("INSERT INTO px_srs(user_id,level,qidx,ease,interval_days,reps,lapses,due) "
               "VALUES(?,?,?,?,?,?,?,?)", (U, 3, 0, 2.5, 1, 1, 0, t.isoformat()))
    txt = plus.exam_tips_text(U)
    check("النصايح فيها الغلطات", "غلطة" in txt, txt[:800])
    check("النصايح فيها البطاقات", "بطاقة" in txt, txt[:800])
    rows = plus.rev_week_rows(U)
    check("الغلطات في الأسبوع", rows[0]["wrongs"] == 1, rows[0])
    check("البطاقات في الأسبوع", rows[0]["cards"] == 1, rows[0])

    # ---------- ٦) امتحان النهارده
    plus.set_level_exam(U, 6, t.isoformat())
    txt = plus.exam_tips_text(U)
    check("النهارده: نصيحة نوم", "نوم بدري" in txt, txt[:900])
    check("النهارده: نصيحة الصبح", "فطار" in txt, txt[:900])

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
