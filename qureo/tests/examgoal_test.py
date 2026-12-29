#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examgoal + /focusquiz في كوريو."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-eg-")
os.environ["DB_PATH"] = str(Path(TMP) / "eg.db")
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
    uid = 8301
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")

    # ---------- 1) هدف الامتحان
    txt = plus.exam_goal_text(uid)
    check("من غير هدف بيقول", "مفيش أهداف" in txt, txt[:160])

    ok, msg = plus.set_exam_goal(uid, 3, 85)
    check("اتحدد الهدف", ok and "85" in msg, msg)
    check("الهدف محفوظ", int(plus.exam_goal(uid, 3)) == 85, plus.exam_goal(uid, 3))
    bad, bmsg = plus.set_exam_goal(uid, 3, 200)
    check("هدف غلط مرفوض", not bad, bmsg)

    txt = plus.exam_goal_text(uid)
    check("النص فيه المستوى", "مستوى 3" in txt, txt[:300])
    check("لسه مفيش نتيجة", "لسه مفيش نتيجة" in txt, txt[:300])

    with plus.db.connection() as c:
        for ago, sc in ((5, 15), (1, 17)):
            ts = (dt.datetime.utcnow() - dt.timedelta(days=ago)).isoformat(sep=" ", timespec="seconds")
            c.execute("INSERT OR REPLACE INTO px_realexam(user_id,level,score,total,ts) "
                      "VALUES(?,?,?,?,?)", (uid, 3, sc, 20, ts))
    rows = plus.exam_goal_rows(uid)
    check("صف واحد", len(rows) == 1, rows)
    check("أحسن 85", int(round(rows[0]["best"])) == 85, rows[0])
    check("٢ امتحان", rows[0]["n"] == 2, rows[0])
    txt = plus.exam_goal_text(uid)
    check("النص فيه أحسن نتيجة", "85%" in txt, txt[:400])
    check("بيقول كله على الهدف", "كله على الهدف" in txt, txt[:400])

    plus.set_exam_goal(uid, 2, 90)
    with plus.db.connection() as c:
        c.execute("INSERT OR REPLACE INTO px_realexam(user_id,level,score,total,ts) "
                  "VALUES(?,?,?,?,?)",
                  (uid, 2, 12, 20, dt.datetime.utcnow().isoformat(sep=" ", timespec="seconds")))
    txt = plus.exam_goal_text(uid)
    check("فيه أقرب هدف", "أقرب هدف" in txt, txt[:500])

    # ---------- 2) تركيز مقابل دقة
    txt = plus.focus_quiz_text(uid)
    check("من غير بيانات بيقول", "/daily" in txt, txt[:200])

    t = dt.datetime.utcnow()
    with plus.db.connection() as c:
        for i in range(1, 9):
            deep = i <= 4
            day = (t - dt.timedelta(days=i)).date()
            c.execute("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct,answered_at) "
                      "VALUES(?,?,?,?,?)",
                      (uid, 1, i, 1 if deep else 0, day.isoformat() + " 10:00:00"))
            if deep:
                c.execute("INSERT INTO px_focus(user_id,minutes,started,ends,state) "
                          "VALUES(?,?,?,?,?)",
                          (uid, 30, day.isoformat() + " 09:00:00",
                           day.isoformat() + " 09:30:00", "done"))

    d = plus.focus_quiz_rows(uid)
    check("٤ أسئلة في أيام التركيز", d["deep"]["n"] == 4, d)
    check("٤ أسئلة من غير تركيز", d["light"]["n"] == 4, d)
    check("٤ أيام تركيز", d["focus_days"] == 4, d)
    txt = plus.focus_quiz_text(uid)
    check("بيقول 100%", "100%" in txt, txt[:300])
    check("بيقول التركيز بيفرق", "التركيز بيفرق" in txt, txt[:400])

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات هدف الامتحان والتركيز ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
