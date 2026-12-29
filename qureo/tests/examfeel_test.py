#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examfeel و /examweek في كوريو."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-ef-")
os.environ["DB_PATH"] = str(Path(TMP) / "ef.db")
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
    uid = 7951
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")

    txt = plus.exam_feel_text(uid)
    check("من غير إحساس بيقول", "مسجلتش إحساسك" in txt, txt[:140])

    ok, msg = plus.exam_feel_set(uid, 3, "صعب")
    check("اتسجل الإحساس", ok and "صعب" in msg, msg[:120])
    ok2, msg2 = plus.exam_feel_set(uid, 3, "كلام")
    check("إحساس غلط مرفوض", not ok2, msg2[:100])
    ok3, msg3 = plus.exam_feel_set(uid, "x", "سهل")
    check("رقم غلط مرفوض", not ok3, msg3[:100])

    rows = plus.exam_feel_rows(uid)
    check("فيه صف للمستوى 3", any(r["lv"] == 3 for r in rows), rows)
    check("النتيجة لسه مش مسجلة", [r for r in rows if r["lv"] == 3][0]["pct"] is None, rows)

    txt = plus.exam_feel_text(uid)
    check("بيقول النتيجة مش مسجلة", "ما اتسجلتش" in txt, txt[:200])

    plus.real_exam_add(uid, 3, 16, 20)
    rows = plus.exam_feel_rows(uid)
    r3 = [r for r in rows if r["lv"] == 3][0]
    check("النتيجة اتقرأت", int(round(r3["pct"])) == 80, r3)
    txt = plus.exam_feel_text(uid)
    check("بيقول أحسن من إحساسك", "أحسن من إحساسك" in txt, txt[:250])
    check("فيه نصيحة", "متخافش" in txt, txt[:250])

    plus.exam_feel_set(uid, 2, "easy")
    plus.real_exam_add(uid, 2, 10, 20)
    txt = plus.exam_feel_text(uid)
    check("الإحساس خدعك", "الإحساس خدعك" in txt, txt[:300])

    txt = plus.exam_week_text(uid)
    check("من غير مواعيد بيقول", "مفيش امتحانات" in txt, txt[:140])

    plus.set_level_exam(uid, 2, (plus.today() + dt.timedelta(days=2)).isoformat())
    plus.set_level_exam(uid, 4, (plus.today() + dt.timedelta(days=20)).isoformat())
    plus.set_exam_time(uid, 2, "09:00")
    plus.set_exam_place(uid, 2, "قاعة 3")
    rows = plus.exam_week(uid)
    check("بس القريب في الأسبوع", len(rows) == 1, rows)
    check("فاضل يومين", rows[0]["days"] == 2, rows[0])
    check("الوقت اتقرأ", rows[0]["time"] == "09:00", rows[0])
    txt = plus.exam_week_text(uid)
    check("فيه الوقت", "09:00" in txt, txt[:300])
    check("فيه المكان", "قاعة 3" in txt, txt[:300])
    check("فيه التسخين", "/examwarm 2" in txt, txt[:400])

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات الإحساس وأسبوع الامتحانات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
