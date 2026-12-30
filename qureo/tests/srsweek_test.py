#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /srsweek + /hardday في كوريو."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-sw-")
os.environ["DB_PATH"] = str(Path(TMP) / "sw.db")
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
    uid = 9101
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")
    t = plus.today()

    # ---------- 1) مراجعة البطاقات أسبوع بأسبوع
    txt = plus.srs_week_text(uid)
    check("من غير مراجعة بيقول", "/cards" in txt, txt[:160])

    with plus.db.connection() as c:
        for i in range(5):
            c.execute("INSERT INTO px_events(user_id,kind,data,ts) VALUES(?,?,?,?)",
                      (uid, "srs_answer", "x", t.isoformat() + " 10:00:00"))
        for i in range(2):
            c.execute("INSERT INTO px_events(user_id,kind,data,ts) VALUES(?,?,?,?)",
                      (uid, "srs_grade", "x",
                       (t - dt.timedelta(days=9)).isoformat() + " 10:00:00"))

    rows = plus.srs_week_rows(uid)
    check("٦ أسابيع", len(rows) == 6, len(rows))
    check("الأسبوع ده ٥", rows[0]["n"] == 5, rows[0])
    check("اللي فات ٢", rows[1]["n"] == 2, rows[1])
    txt = plus.srs_week_text(uid)
    check("النص فيه ٥", "5" in txt, txt[:400])

    # ---------- 2) أوحش أيامك
    txt = plus.hard_day_text(uid)
    check("من غير أخطاء بيقول", "مفيش أخطاء" in txt, txt[:160])

    with plus.db.connection() as c:
        for qi in range(1, 5):
            c.execute("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
                      "VALUES(?,?,?,?,?,?)",
                      (uid, 2, qi, 1, 0, (t - dt.timedelta(days=3)).isoformat()))
        c.execute("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
                  "VALUES(?,?,?,?,?,?)",
                  (uid, 3, 1, 1, 0, (t - dt.timedelta(days=5)).isoformat()))

    rows = plus.hard_day_rows(uid)
    check("يومين", len(rows) == 2, rows)
    check("الأوحش ٤", rows[0]["n"] == 4, rows[0])
    txt = plus.hard_day_text(uid)
    check("النص فيه التاريخ", (t - dt.timedelta(days=3)).isoformat() in txt, txt[:400])
    check("النص فيه تحذير", "ضعف" in txt, txt[:600])

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات مراجعة البطاقات وأوحش الأيام ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
