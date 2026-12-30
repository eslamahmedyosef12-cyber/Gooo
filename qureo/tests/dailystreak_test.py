#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /dailystreak + /mockweek في كوريو."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-ds-")
os.environ["DB_PATH"] = str(Path(TMP) / "ds.db")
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
    uid = 10001
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")
    t = plus.today()

    # ---------- 1) سلسلة التحدي اليومي
    txt = plus.daily_streak_text(uid)
    check("من غير تحدي بيقول", "/daily" in txt, txt[:160])

    with plus.db.connection() as c:
        for ago in (0, 1, 2):
            c.execute("INSERT OR REPLACE INTO px_daily(user_id,day,picked,answers,done) "
                      "VALUES(?,?,?,?,?)",
                      (uid, (t - dt.timedelta(days=ago)).isoformat(), "[]", "[]",
                       (t - dt.timedelta(days=ago)).isoformat()))
        c.execute("INSERT OR REPLACE INTO px_daily(user_id,day,picked,answers,done) "
                  "VALUES(?,?,?,?,?)",
                  (uid, (t - dt.timedelta(days=20)).isoformat(), "[]", "[]",
                   (t - dt.timedelta(days=20)).isoformat()))

    d = plus.daily_streak(uid)
    check("سلسلة ٣", d["cur"] == 3, d)
    check("أطول ٣", d["best"] == 3, d)
    check("٤ أيام", d["days"] == 4, d)
    txt = plus.daily_streak_text(uid)
    check("النص فيه السلسلة", "سلسلتك الحالية" in txt, txt[:300])

    # ---------- 2) المحاكاة أسبوع بأسبوع
    txt = plus.mock_week_text(uid)
    check("من غير محاكاة بيقول", "/mock" in txt, txt[:160])

    with plus.db.connection() as c:
        for ago, sc in ((1, 6), (2, 8), (10, 5)):
            day = (t - dt.timedelta(days=ago)).isoformat()
            c.execute("INSERT INTO px_mock(user_id,picked,answers,started,deadline,state,score,total) "
                      "VALUES(?,?,?,?,?,?,?,?)",
                      (uid, "{}", "{}", day + " 10:00:00", day + " 10:10:00",
                       "done", sc, 10))

    rows = plus.mock_week_rows(uid)
    check("٦ أسابيع", len(rows) == 6, len(rows))
    check("الأسبوع ده ٢", rows[0]["n"] == 2, rows[0])
    check("متوسط 70", int(round(rows[0]["avg"])) == 70, rows[0])
    check("اللي قبل أسبوعين ١", rows[1]["n"] == 1, rows[1])
    txt = plus.mock_week_text(uid)
    check("النص فيه متوسط", "متوسط" in txt, txt[:400])

    cmds = [getattr(h, "commands", None) for h in plus.command_handlers()]
    check("أمر dailystreak متسجل", any(c and "dailystreak" in c for c in cmds), cmds[:5])
    check("أمر mockweek متسجل", any(c and "mockweek" in c for c in cmds), cmds[:5])

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات سلسلة التحدي والمحاكاة الأسبوعية ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
