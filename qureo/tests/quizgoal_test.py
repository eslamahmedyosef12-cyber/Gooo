#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /quizgoal + /mistakelag في كوريو."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-qg-")
os.environ["DB_PATH"] = str(Path(TMP) / "qg.db")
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
    uid = 8701
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")
    t = plus.today()

    # ---------- 1) هدف الأسئلة
    txt = plus.quiz_goal_text(uid)
    check("من غير هدف بيقول", "/quizgoal 20" in txt, txt[:200])
    check("الهدف صفر", plus.quiz_goal(uid) == 0, plus.quiz_goal(uid))

    ok, msg = plus.set_quiz_goal(uid, 20)
    check("اتحدد", ok and plus.quiz_goal(uid) == 20, msg)
    bad, _b = plus.set_quiz_goal(uid, 999)
    check("كبير مرفوض", not bad)
    bad2, _b2 = plus.set_quiz_goal(uid, "abc")
    check("غير رقم مرفوض", not bad2)

    with plus.db.connection() as c:
        for i in range(1, 8):
            c.execute("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct,answered_at) "
                      "VALUES(?,?,?,?,?)", (uid, 1, i, 1, t.isoformat() + " 09:00:00"))
    check("٧ النهاردة", plus.quiz_today(uid) == 7, plus.quiz_today(uid))
    txt = plus.quiz_goal_text(uid)
    check("النص فيه ٢٠", "20" in txt, txt[:300])
    check("النص فيه ٧", "7" in txt, txt[:300])
    check("النص فيه فاضل", "فاضل" in txt, txt[:400])

    # يوم كامل حقق الهدف
    with plus.db.connection() as c:
        for i in range(1, 21):
            c.execute("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct,answered_at) "
                      "VALUES(?,?,?,?,?)",
                      (uid, 2, i, 1, (t - dt.timedelta(days=1)).isoformat() + " 09:00:00"))
    hits, active = plus.quiz_goal_days(uid)
    check("يوم واحد حقق الهدف", hits == 1, (hits, active))

    # ---------- 2) وقت سد الغلطة
    txt = plus.mistake_lag_text(uid)
    check("من غير مقفول بيقول", "/mistakewin" in txt, txt[:200])

    with plus.db.connection() as c:
        c.execute("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
                  "VALUES(?,?,?,?,?,?)", (uid, 3, 1, 2, 0, (t - dt.timedelta(days=10)).isoformat()))
        c.execute("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
                  "VALUES(?,?,?,?,?,?)", (uid, 3, 2, 1, 0, (t - dt.timedelta(days=4)).isoformat()))

    ok1 = plus.master_mistake(uid, 3, 1)
    ok2 = plus.master_mistake(uid, 3, 2)
    check("اتقفلوا", ok1 and ok2, (ok1, ok2))
    lags = plus.mistake_lag(uid)
    check("متوسط ٧ أيام", lags and int(round(sum(lags) / len(lags))) == 7, lags)
    txt = plus.mistake_lag_text(uid)
    check("النص فيه المتوسط", "متوسط الوقت" in txt, txt[:300])

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات هدف الأسئلة ووقت سد الغلطة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
