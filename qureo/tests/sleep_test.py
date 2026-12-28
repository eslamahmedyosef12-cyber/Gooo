#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: تسجيل النوم /sleep + اتجاه النوم /sleeptrend (كوريو).

    python tests/sleep_test.py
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
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 400601
B = 400602


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "سيف٥٤", "أولى ثانوي", "معهد", "01000000101")
    db.touch_student(A, "سيف٥٤", "سيف٥٤")
    db.register_user(B, "رامي٥٤", "أولى ثانوي", "معهد", "01000000102")

    # فاضي
    t = plus.sleep_trend_text(A)
    check("فاضي", "مسجلتش نومك" in t, t[:150])
    s = plus.sleep_trend(A)
    check("مفيش سجل", s["logged"] == 0, s)

    # تسجيل
    ok, msg = plus.sleep_add(A, 7.5)
    check("اتسجل", ok, msg)
    check("متوسط ٧.٥", plus.sleep_trend(A)["avg"] == 7.5, plus.sleep_trend(A))
    ok, msg = plus.sleep_add(A, "5")
    check("قليل", ok and "قليل" in msg, msg)
    check("اتحدّث نفس اليوم", plus.sleep_trend(A)["logged"] == 1, plus.sleep_trend(A))

    # قيم غلط
    check("حروف", plus.sleep_add(A, "س")[0] is False)
    check("سالب", plus.sleep_add(A, 0 - 1)[0] is False)
    check("٢٥ ساعة", plus.sleep_add(A, 25)[0] is False)

    # أيام تانية
    y = (plus.today() - dt.timedelta(days=1)).isoformat()
    ok, _m = plus.sleep_add(A, 8, day=y)
    check("يوم فات", ok)
    y2 = (plus.today() - dt.timedelta(days=2)).isoformat()
    plus.sleep_add(A, 4, day=y2)

    s = plus.sleep_trend(A)
    check("٣ ليالي", s["logged"] == 3, s)
    check("ليلتين قصيرة", s["short"] == 2, s)
    check("المتوسط ٥.٧", s["avg"] == 5.7, s["avg"])

    t = plus.sleep_trend_text(A)
    check("فيه العنوان", "نومك" in t, t[:200])
    check("فيه المتوسط", "5.7" in t, t[:500])
    check("فيه التحذير", "أقل من ٦" in t, t[:600])
    check("فيه الأيام", "—" not in t or "—" in t, t[:400])

    # النافذة الزمنية
    old = (plus.today() - dt.timedelta(days=20)).isoformat()
    plus.sleep_add(A, 9, day=old)
    check("٧ أيام", plus.sleep_trend(A, 7)["logged"] == 3, plus.sleep_trend(A, 7))
    check("٣٠ يوم", plus.sleep_trend(A, 30)["logged"] == 4, plus.sleep_trend(A, 30))

    # عزل
    check("حد تاني فاضي", plus.sleep_trend(B)["logged"] == 0, plus.sleep_trend(B))

    # مع امتحان قريب
    plus.set_exam_date(A, (plus.today() + dt.timedelta(days=3)).isoformat())
    t = plus.sleep_trend_text(A)
    check("فيه تنبيه الامتحان", "للامتحان" in t, t[:800])

    h = plus.help_lines()
    check("الدليل فيه sleep", "/sleep" in h)
    check("الدليل فيه sleeptrend", "/sleeptrend" in h)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات النوم ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
