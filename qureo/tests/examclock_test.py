#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examclock و /quizpace في كوريو."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-ec-")
os.environ["DB_PATH"] = str(Path(TMP) / "ec.db")
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "900001"

import plus  # noqa: E402

FAILS = []


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    plus.db.init_db()
    plus.ensure()
    uid = 8071
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")
    td = plus.today()

    ok, msg = plus.exam_clock(uid, 3)
    check("من غير وقت مرفوض", not ok and "/examtime 3" in msg, msg[:120])

    plus.set_level_exam(uid, 3, (td + dt.timedelta(days=3)).isoformat())
    plus.set_exam_time(uid, 3, "09:00")
    plus.set_exam_place(uid, 3, "قاعة 3")
    d = plus.exam_clock(uid, 3)
    check("حسب الصحيان", d["wake"] == "07:00", d)
    check("حسب الخروج", d["leave"] == "08:15", d)
    check("حسب الوصول", d["arrive"] == "08:30", d)
    check("فاضل 3 أيام", d["days"] == 3, d)
    txt = plus.exam_clock_text(uid, 3)
    check("النص فيه الصحيان", "07:00" in txt, txt[:300])
    check("النص فيه الشنطة", "/examkit" in txt, txt[:400])

    plus.set_exam_time(uid, 2, "00:20")
    plus.set_level_exam(uid, 2, (td + dt.timedelta(days=4)).isoformat())
    d2 = plus.exam_clock(uid, 2)
    check("بعد نص الليل", d2["leave"] == "23:35", d2)

    ok3, msg3 = plus.exam_clock(uid, "x")
    check("رقم غلط مرفوض", not ok3, msg3[:80])

    # سرعة التمرين
    txt = plus.quiz_pace_text(uid)
    check("من غير تمرين بيقول", "لسه ما جاوبتش" in txt, txt[:140])

    with plus.db.connection() as c:
        for i in range(1, 7):
            c.execute("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct,answered_at) "
                      "VALUES(?,?,?,?,?)", (uid, 1, i, 1 if i <= 4 else 0, td.isoformat()))
        for i in range(7, 11):
            c.execute("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct,answered_at) "
                      "VALUES(?,?,?,?,?)",
                      (uid, 1, i, 0, (td - dt.timedelta(days=9)).isoformat()))

    d = plus.quiz_pace(uid)
    check("عدّ آخر أسبوع", d["this"]["n"] == 6, d)
    check("عدّ الأسبوع اللي قبله", d["last"]["n"] == 4, d)
    txt = plus.quiz_pace_text(uid)
    check("النص فيه الزيادة", "بتتمرن أكتر" in txt, txt[:300])
    check("النص فيه الدقة", "67%" in txt, txt[:300])

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات ساعة الامتحان وسرعة التمرين ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
