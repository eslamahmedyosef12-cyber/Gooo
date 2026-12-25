#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: سؤال اليوم أسبوع بأسبوع /qotdweek + أخطاء ظهرت مقابل اتصححت /mistakewin (كوريو).

    python tests/qotdweek_mistakewin_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-qw-")
os.environ["DB_PATH"] = str(Path(TMP) / "qw.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 211101
B = 211102


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "يوسف٢"), (B, "مروة")):
        db.register_user(uid, name, "تانية ثانوي", "معهد", "0100000000%d" % (uid % 10))
        db.touch_student(uid, name, name)
    td = plus.today()

    # ---------- سؤال اليوم أسبوع بأسبوع
    check("من غير إجابات", "مفيش إجابات على سؤال اليوم" in plus.qotd_week_text(A),
          plus.qotd_week_text(A)[:200])

    # الأسبوع الحالي: ٣ أيام، ٢ صح. اللي فات: ٤ أيام، ١ صح.
    for off, ok in ((0, 1), (1, 1), (2, 0)):
        plus._exec("INSERT INTO px_qotd(user_id,day,level,qidx,opt,correct) "
                   "VALUES(?,?,?,?,?,?)",
                   (A, (td - dt.timedelta(days=off)).isoformat(), 1, 1, 1, ok))
    for off, ok in ((7, 1), (8, 0), (9, 0), (10, 0)):
        plus._exec("INSERT INTO px_qotd(user_id,day,level,qidx,opt,correct) "
                   "VALUES(?,?,?,?,?,?)",
                   (A, (td - dt.timedelta(days=off)).isoformat(), 1, 1, 1, ok))

    rows = plus.qotd_week(A, 2)
    check("أسبوعين", len(rows) == 2, rows)
    check("الحالي ٣ أيام", rows[0]["days"] == 3, rows[0])
    check("الحالي ٢ صح", rows[0]["right"] == 2, rows[0])
    check("الحالي ٦٧٪", rows[0]["pct"] == 67, rows[0])
    check("اللي فات ٤ أيام", rows[1]["days"] == 4, rows[1])
    check("اللي فات ٢٥٪", rows[1]["pct"] == 25, rows[1])

    txt = plus.qotd_week_text(A)
    check("النص فيه أسبوع", "أسبوع" in txt, txt[:300])
    check("النص فيه التحسن", "أحسن" in txt, txt[:500])
    check("النص فيه 67", "67" in txt, txt[:400])

    # ---------- أخطاء ظهرت مقابل اتصححت
    txt = plus.mistake_window_text(B)
    check("من غير أخطاء", "مفيش أخطاء مسجلة" in txt, txt[:200])

    now_ts = td.isoformat() + " 12:00:00"
    for i in range(3):
        plus._exec("INSERT INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
                   "VALUES(?,?,?,?,0,?)", (A, 1, i + 1, 1, now_ts))
    plus._exec("INSERT INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
               "VALUES(?,?,?,?,0,?)", (A, 1, 9, 1, "2026-01-01 12:00:00"))
    for i in range(2):
        plus._exec("INSERT INTO px_events(user_id,kind,data,ts) VALUES(?,?,?,?)",
                   (A, "mistake_fixed", "1:%d" % (i + 1), now_ts))

    d = plus.mistake_window(A, 7)
    check("٣ جداد", d["new"] == 3, d["new"])
    check("٢ اتصححوا", d["fixed"] == 2, d["fixed"])
    check("الصافي +١", d["net"] == 1, d["net"])
    check("٤ مفتوحين", d["open"] == 4, d["open"])

    txt = plus.mistake_window_text(A)
    check("النص فيه ظهر جديد", "ظهر جديد" in txt, txt[:300])
    check("النص فيه اتصحح", "اتصلح" in txt, txt[:400])
    check("النص فيه تحذير الزيادة", "بتزيد أسرع" in txt, txt[:500])

    for i in range(3):
        plus._exec("INSERT INTO px_events(user_id,kind,data,ts) VALUES(?,?,?,?)",
                   (A, "mistake_fixed", "1:%d" % (i + 3), now_ts))
    txt = plus.mistake_window_text(A)
    check("النص فيه بصلح أكتر", "بتصلح أكتر" in txt, txt[:500])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات سؤال اليوم وميزان الأخطاء ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
