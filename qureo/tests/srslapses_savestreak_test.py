#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: بطاقات بتنساها /srslapses + أنقذ سلسلتك /savestreak (كوريو).

    python tests/srslapses_savestreak_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-sl-")
os.environ["DB_PATH"] = str(Path(TMP) / "sl.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 210501
B = 210502


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "ياسمين"), (B, "أدهم")):
        db.register_user(uid, name, "تانية ثانوي", "معهد", "0100000000%d" % (uid % 10))
        db.touch_student(uid, name, name)
    td = plus.today()

    # ---------- بطاقات بتنساها
    check("من غير نسيان", "مفيش بطاقة بتنساها" in plus.srs_lapses_text(A),
          plus.srs_lapses_text(A)[:200])

    cards = [(1, 2, 4), (1, 5, 1), (2, 3, 2), (2, 1, 0)]
    for lv, qi, lap in cards:
        plus._exec("INSERT INTO px_srs(user_id,level,qidx,lapses,reps,interval_days) "
                   "VALUES(?,?,?,?,?,?)", (A, lv, qi, lap, max(1, lap), 3))
    rows = plus.srs_lapses(A, 10)
    check("٣ بطاقات فيها نسيان", len(rows) == 3, rows)
    check("الأكتر نسيان الأول", rows[0]["lapses"] == 4 and rows[0]["qidx"] == 2, rows[0])
    check("البطاقة اللي من غير نسيان مش موجودة",
          not any(r["qidx"] == 1 and r["level"] == 2 for r in rows), rows)
    lv = plus.srs_lapse_levels(A)
    check("مستوى ١ فيه نسيان أكتر", lv[0]["level"] == 1, lv)
    check("مستوى ١: نسيان ٥", lv[0]["lapses"] == 5, lv[0])
    check("مستوى ١: بطاقتين", lv[0]["cards"] == 2, lv[0])

    txt = plus.srs_lapses_text(A)
    check("النص فيه العدد", "3" in txt, txt[:300])
    check("النص فيه أكتر مستوى", "أكتر مستوى بيتعبك" in txt, txt[:400])
    check("النص فيه نصيحة", "drill" in txt, txt[:600])

    # ---------- أنقذ سلسلتك
    d = plus.streak_guard(B)
    check("طالب جديد مش آمن", d["safe"] is False, d)
    txt = plus.save_streak_text(B)
    check("النص بيحث على البدء", "ابدأ" in txt or "سلسلتك" in txt, txt[:300])

    plus._exec("UPDATE students SET streak=6, best_streak=9, last_active=? WHERE user_id=?",
               (td.isoformat(), A))
    d = plus.streak_guard(A)
    check("نشاط النهارده = آمن", d["safe"] is True, d)
    check("السلسلة ٦", d["streak"] == 6, d["streak"])
    txt = plus.save_streak_text(A)
    check("النص فيه في أمان", "في أمان" in txt, txt[:300])
    check("النص فيه أحسن سلسلة", "9" in txt, txt[:200])

    plus._exec("UPDATE students SET last_active=? WHERE user_id=?",
               ((td - dt.timedelta(days=1)).isoformat(), A))
    d = plus.streak_guard(A)
    check("آخر نشاط امبارح = مش آمن", d["safe"] is False and d["gap"] == 1, d)
    txt = plus.save_streak_text(A)
    check("النص بيحذر من وقوع السلسلة", "هتقع" in txt, txt[:400])
    check("النص فيه الوقت الباقي", "نص الليل" in txt, txt[:500])
    check("الوقت الباقي في المدى", 0 <= d["left_min"] <= 24 * 60, d["left_min"])

    plus._exec("UPDATE students SET last_active=? WHERE user_id=?",
               ((td - dt.timedelta(days=3)).isoformat(), A))
    d = plus.streak_guard(A)
    check("غايب ٣ أيام من غير تجميد = مقطوعة", d["broken"] is True, d)
    txt = plus.save_streak_text(A)
    check("النص بيقول ابدأ من جديد", "اتقطعت" in txt, txt[:400])

    plus._exec("INSERT INTO px_freeze(user_id,freezes,used) VALUES(?,2,0) "
               "ON CONFLICT(user_id) DO UPDATE SET freezes=2", (A,))
    d = plus.streak_guard(A)
    check("مع تجميد مش مقطوعة", d["broken"] is False and d["freezes"] == 2, d)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات البطاقات المنسية والسلسلة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
