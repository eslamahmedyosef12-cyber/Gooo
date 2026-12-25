#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: مبارزاتك الأسبوع ده /duelweek + أحسن وقت للتركيز /focusbest (كوريو).

    python tests/duelweek_focusbest_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-dw-")
os.environ["DB_PATH"] = str(Path(TMP) / "dw.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 211201
B = 211202


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def duel(code, host, guest, hs, gs, state, created):
    plus._exec("INSERT INTO px_duel(code,host,guest,picked,host_score,guest_score,state,created) "
               "VALUES(?,?,?,?,?,?,?,?)",
               (code, host, guest, "[]", hs, gs, state, created))


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "ريم"), (B, "أمجد")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "0100000000%d" % (uid % 10))
        db.touch_student(uid, name, name)
    td = plus.today()

    # ---------- مبارزاتك
    check("من غير مبارزات", "مفيش مبارزات خلصت" in plus.duel_week_text(A),
          plus.duel_week_text(A)[:200])

    duel("AAA11", A, B, 4, 2, "done", td.isoformat() + " 12:00:00")   # فوز
    duel("BBB22", B, A, 5, 3, "done", (td - dt.timedelta(days=1)).isoformat() + " 12:00:00")  # خسارة
    duel("CCC33", A, B, 2, 2, "done", (td - dt.timedelta(days=2)).isoformat() + " 12:00:00")  # تعادل
    duel("DDD44", A, B, 0, 0, "waiting", td.isoformat() + " 13:00:00")  # مستني خصم
    duel("EEE55", A, B, 5, 1, "done", (td - dt.timedelta(days=9)).isoformat() + " 12:00:00")  # الأسبوع اللي فات

    d = plus.duel_week(A, 7)
    check("٣ مباريات الأسبوع ده", d["now"]["games"] == 3, d["now"])
    check("فوز واحد", d["now"]["wins"] == 1, d["now"])
    check("خسارة واحدة", d["now"]["losses"] == 1, d["now"])
    check("تعادل واحد", d["now"]["draws"] == 1, d["now"])
    check("نسبة ٣٣٪", d["now"]["pct"] == 33, d["now"])
    check("واحد مستني خصم", d["waiting"] == 1, d["waiting"])
    check("الأسبوع اللي فات مباراة", d["prev"]["games"] == 1, d["prev"])
    check("الأسبوع اللي فات ١٠٠٪", d["prev"]["pct"] == 100, d["prev"])

    txt = plus.duel_week_text(A, 7)
    check("النص فيه لعبت", "لعبت" in txt, txt[:300])
    check("النص فيه نسبة الفوز", "نسبة الفوز" in txt, txt[:400])
    check("النص فيه مستني خصم", "مستني خصم" in txt, txt[:500])
    check("النص فيه الأسبوع اللي فات", "الأسبوع اللي فات" in txt, txt[:600])

    # ---------- أحسن وقت للتركيز
    check("من غير جلسات", "مفيش جلسات تركيز" in plus.focus_best_text(A),
          plus.focus_best_text(A)[:200])

    rows = [(25, "09:10:00", "done"), (25, "09:40:00", "done"), (45, "21:15:00", "done"),
            (25, "21:45:00", "cancelled")]
    for minutes, clock, state in rows:
        plus._exec("INSERT INTO px_focus(user_id,minutes,started,ends,state) VALUES(?,?,?,?,?)",
                   (A, minutes, td.isoformat() + " " + clock, td.isoformat() + " " + clock, state))

    d = plus.focus_best(A, 30)
    check("٣ جلسات مكتملة", d["sessions"] == 3, d["sessions"])
    check("٩٥ دقيقة", d["minutes"] == 95, d["minutes"])
    check("المتوسط ٣٢", int(round(d["avg"])) == 32, d["avg"])
    check("أحسن ساعة ٩", d["best"]["h"] == 9, d["best"])
    check("ساعة ٩ فيها جلستين", d["best"]["n"] == 2, d["best"])
    check("الملغية مش محسوبة", sum(r["n"] for r in d["rows"]) == 3, d["rows"])

    txt = plus.focus_best_text(A, 30)
    check("النص فيه الجلسات", "جلسات مكتملة" in txt, txt[:300])
    check("النص فيه أحسن ساعة", "أحسن ساعة" in txt, txt[:500])
    check("النص فيه 9:00", "9:00" in txt, txt[:400])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات المبارزات وأحسن وقت ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
