#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: دقة إجاباتك حسب يوم الأسبوع /weekday + توقع الرتبة /ranketa (كوريو).

    python tests/weekday_ranketa_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-wd-")
os.environ["DB_PATH"] = str(Path(TMP) / "wd.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 210201
B = 210202
C = 210203


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def add_event(uid, kind, data, day):
    """حدث في نص نهار اليوم المحلي (UTC) — عشان اليوم ميتلخبطش في التحويل."""
    ts = "%s 12:00:00" % day.isoformat()
    plus._exec("INSERT INTO px_events(user_id,kind,data,ts) VALUES(?,?,?,?)",
               (int(uid), kind, data, ts))


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "سالي"), (B, "كريم"), (C, "منى")):
        db.register_user(uid, name, "تانية ثانوي", "معهد", "0100000000%d" % (uid % 10))
        db.touch_student(uid, name, name)

    td = plus.today()
    dA = td - dt.timedelta(days=2)
    dB = td - dt.timedelta(days=5)
    check("اليومين مش نفس يوم الأسبوع", dA.weekday() != dB.weekday(),
          (dA.weekday(), dB.weekday()))

    # ---------- يوم A: ٥ إجابات، ٤ صح = ٨٠٪
    for i in range(4):
        add_event(A, "daily_answer", "lv1:ok", dA)
    add_event(A, "daily_answer", "lv1:no", dA)
    # ---------- يوم B: ٦ إجابات، ٢ صح = ٣٣٪
    for i in range(2):
        add_event(A, "srs_answer", "ok", dB)
    for i in range(4):
        add_event(A, "srs_answer", "no", dB)

    rows = plus.weekday_stats(A, 28)
    check("٧ أيام في النتيجة", len(rows) == 7, len(rows))
    ra = [r for r in rows if r["wd"] == dA.weekday()][0]
    rb = [r for r in rows if r["wd"] == dB.weekday()][0]
    check("يوم A: ٥ إجابات", ra["n"] == 5, ra)
    check("يوم A: ٤ صح", ra["ok"] == 4, ra)
    check("يوم A: ٨٠٪", ra["pct"] == 80, ra)
    check("يوم B: ٦ إجابات", rb["n"] == 6, rb)
    check("يوم B: ٣٣٪", rb["pct"] == 33, rb)
    empty = [r for r in rows if r["n"] == 0]
    check("الأيام الفاضية pct = None", len(empty) == 5 and all(r["pct"] is None for r in empty),
          [(r["name"], r["n"], r["pct"]) for r in empty])

    best, worst = plus.weekday_best(rows)
    check("أحسن يوم = A", best is not None and best["wd"] == dA.weekday(), best)
    check("أضعف يوم = B", worst is not None and worst["wd"] == dB.weekday(), worst)
    none_best = plus.weekday_best(rows, min_answers=10)
    check("الحد الأعلى بيرجّع None", none_best == (None, None), none_best)

    txt = plus.weekday_text(A, 28)
    check("النص فيه ٨٠٪", "80%" in txt, txt[:200])
    check("النص فيه اسم اليوم", ra["name"] in txt, txt[:200])
    check("النص فيه أحسن يوم", "أحسن يوم" in txt, txt[:300])

    empty_txt = plus.weekday_text(C, 28)
    check("طالب من غير إجابات", "مفيش إجابات" in empty_txt, empty_txt[:200])

    # ---------- توقع الرتبة
    plus.award(B, 40, "daily")            # النهارده ٤٠
    add_event(B, "xp", "mock:20", td - dt.timedelta(days=1))
    add_event(B, "xp", "card:10", td - dt.timedelta(days=2))

    d = plus.rank_eta(B, 14)
    check("XP الكلي ٧٠", d["total"] == 70, d["total"])
    check("٣ أيام فيها نقاط", d["active_days"] == 3, d["active_days"])
    check("المتوسط ٥/يوم", abs(d["avg"] - 5.0) < 1e-9, d["avg"])
    check("xp الطالب = 40", d["xp"] == db.xp_of(B), (d["xp"], db.xp_of(B)))
    check("الرتبة من rank_of", d["rank"] == plus.rank_of(d["xp"])[0], d["rank"])
    check("الرتبة الجاية من rank_of", d["next"] == plus.rank_of(d["xp"])[1], d["next"])
    check("فاضل ٨٠ XP", d["left"] == 80, d["left"])
    check("التاريخ المتوقع بعد ١٦ يوم",
          d["eta"] is not None and (d["eta"] - td).days == 16, d["eta"])

    txt = plus.rank_eta_text(B, 14)
    check("النص فيه المتوسط", "5.0" in txt, txt[:300])
    check("النص فيه توقع التاريخ", d["eta"].isoformat() in txt, txt[:400])
    check("النص فيه هدف ٧ أيام", "7 يوم" in txt, txt[:400])

    dz = plus.rank_eta(C, 14)
    check("من غير نقاط: المتوسط صفر", dz["avg"] == 0, dz["avg"])
    check("من غير نقاط: مفيش تاريخ", dz["eta"] is None, dz["eta"])
    ztxt = plus.rank_eta_text(C, 14)
    check("نص من غير نقاط", "مفيش نقاط" in ztxt, ztxt[:200])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات أيام الأسبوع وتوقع الرتبة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
