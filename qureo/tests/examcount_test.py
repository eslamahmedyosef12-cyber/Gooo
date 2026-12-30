#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examcount في كوريو."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-ec2-")
os.environ["DB_PATH"] = str(Path(TMP) / "ec2.db")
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
    uid = 8601
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")
    t = plus.today()

    txt = plus.exam_count_text(uid)
    check("من غير امتحانات بيقول", "/examdate" in txt, txt[:160])

    plus.set_level_exam(uid, 3, (t + dt.timedelta(days=2)).isoformat())
    plus.set_level_exam(uid, 4, (t + dt.timedelta(days=9)).isoformat())
    plus.set_exam_time(uid, 3, "09:00")
    plus.set_exam_place(uid, 3, "قاعة 3")
    plus.set_exam_goal(uid, 3, 85)

    with plus.db.connection() as c:
        for qi in (1, 2):
            c.execute("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
                      "VALUES(?,?,?,?,?,?)", (uid, 3, qi, 1, 0, t.isoformat()))
        c.execute("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct,answered_at) "
                  "VALUES(?,?,?,?,?)", (uid, 3, 1, 1, t.isoformat() + " 10:00:00"))

    rows = plus.exam_count_rows(uid)
    check("امتحانين", len(rows) == 2, len(rows))
    r3 = [r for r in rows if r["level"] == 3][0]
    check("فاضل يومين", r3["days"] == 2, r3)
    check("الوقت متسجل", r3["time"] == "09:00", r3)
    check("المكان متسجل", r3["place"] == "قاعة 3", r3)
    check("غلطتين مفتوحة", r3["mis"] == 2, r3)
    check("الهدف 85", int(r3["goal"]) == 85, r3)
    check("الدقة 100", int(round(r3["acc"])) == 100, r3)

    txt = plus.exam_count_text(uid)
    check("النص فيه المستوى", "مستوى 3" in txt, txt[:400])
    check("النص فيه بعد يومين", "بعد 2 يوم" in txt, txt[:400])
    check("النص فيه الغلطات", "غلطة مفتوحة" in txt, txt[:500])
    check("النص فيه ورقة الأخطاء", "/mistakesheet 3" in txt, txt[:600])
    check("النص فيه خطة الساعة", "/examclock 3" in txt, txt[:600])

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات عداد الامتحانات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
