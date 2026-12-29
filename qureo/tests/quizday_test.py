#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /quizday + /mocktrend في كوريو."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-qd-")
os.environ["DB_PATH"] = str(Path(TMP) / "qd.db")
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


def day_str(days_ago, weekday):
    """أقرب تاريخ قبل كذا يوم بيوافق يوم الأسبوع المطلوب."""
    d = dt.datetime.utcnow().date() - dt.timedelta(days=days_ago)
    while d.weekday() != weekday:
        d -= dt.timedelta(days=1)
    return d


def main():
    plus.db.init_db()
    plus.ensure()
    uid = 8201
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")

    # ---------- 1) يوم التمرين
    txt = plus.quiz_day_text(uid)
    check("من غير تمرين بيقول", "٤ إجابات" in txt, txt[:160])

    good_day = day_str(3, 1)   # ثلاثاء
    bad_day = day_str(4, 5)    # سبت
    with plus.db.connection() as c:
        for i in range(1, 6):
            c.execute("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct,answered_at) "
                      "VALUES(?,?,?,?,?)",
                      (uid, 1, i, 1, good_day.isoformat() + " 09:00:00"))
        for i in range(6, 10):
            c.execute("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct,answered_at) "
                      "VALUES(?,?,?,?,?)",
                      (uid, 1, i, 0, bad_day.isoformat() + " 20:00:00"))

    hist = plus.quiz_day(uid)
    check("فيه يومين", len(hist) == 2, hist)
    check("يوم كويس 100%", hist.get(1, {}).get("c") == 5, hist)
    txt = plus.quiz_day_text(uid)
    check("بيقول أحسن يوم", "أعلى دقة" in txt, txt[:200])
    check("فيه الثلاثاء", "الثلاثاء" in txt, txt[:300])
    check("فيه السبب/الفرق", "بتحل أحسن" in txt, txt[:400])

    # ---------- 2) تطور المحاكاة
    txt = plus.mock_trend_text(uid)
    check("من غير محاكاة بيقول", "/mock" in txt and "لسه" in txt, txt[:160])

    with plus.db.connection() as c:
        rows = [(4, 4, 10), (3, 6, 10), (2, 8, 10)]
        for ago, sc, tot in rows:
            d = dt.datetime.utcnow() - dt.timedelta(days=ago)
            c.execute("INSERT INTO px_mock(user_id,picked,answers,started,deadline,state,score,total) "
                      "VALUES(?,?,?,?,?,?,?,?)",
                      (uid, "{}", "{}", d.isoformat(sep=" ", timespec="seconds"),
                       d.isoformat(sep=" ", timespec="seconds"), "done", sc, tot))

    trend = plus.mock_trend(uid)
    check("٣ امتحانات", len(trend) == 3, len(trend))
    check("الأحدث الأول", int(round(trend[0]["pct"])) == 80, trend)
    txt = plus.mock_trend_text(uid)
    check("فيه النسب", "80%" in txt, txt[:300])
    check("بيقول اتحسنت", "اتحسنت" in txt, txt[:500])
    check("فيه أمر الأخطاء", "/mistakes" in txt or "/mockhistory" in txt, txt[:500])

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات يوم التمرين وتطور المحاكاة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
