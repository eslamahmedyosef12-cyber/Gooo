#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: مذاكرة الفصل برّه البوت /classoffline + سطر برّه البوت في تقرير الأهل (كوريو).

    python tests/classoffline_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-co-")
os.environ["DB_PATH"] = str(Path(TMP) / "co.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 400401
B = 400402
C = 400403


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "يوسف٥٢", "أولى ثانوي", "معهد", "01000000081")
    db.touch_student(A, "يوسف٥٢", "يوسف٥٢")
    db.register_user(B, "باسم٥٢", "أولى ثانوي", "معهد", "01000000082")
    db.touch_student(B, "باسم٥٢", "باسم٥٢")
    db.register_user(C, "كريم٥٢", "أولى ثانوي", "معهد", "01000000083")
    db.touch_student(C, "كريم٥٢", "كريم٥٢")

    # مفيش تسجيلات
    s = plus.class_offline_stats()
    check("٣ طلاب", s["students"] == 3, s)
    check("مفيش مسجلين", s["logged"] == 0, s)
    t = plus.class_offline_text()
    check("نص فاضي", "مفيش طالب سجّل" in t, t[:200])

    # تسجيلات
    plus.offline_add(A, 3, 120)
    plus.offline_add(A, 4, 60)
    plus.offline_add(B, 2, 45)

    s = plus.class_offline_stats()
    check("اتنين سجلوا", s["logged"] == 2, s)
    check("الإجمالي ٢٢٥", s["total"] == 225, s)
    check("المتوسط ١١٢", s["avg"] == 112 or s["avg"] == 113, s["avg"])

    rows = plus.class_offline_rows(7, 5)
    check("الترتيب صح", rows[0]["name"] == "يوسف٥٢" and rows[0]["minutes"] == 180, rows[:2])
    check("التاني باسم", rows[1]["minutes"] == 45, rows[:2])
    check("جلسات صح", rows[0]["sessions"] == 2, rows[0])

    t = plus.class_offline_text()
    check("فيه العدد", "2" in t and "من" in t, t[:300])
    check("فيه الاسم", "يوسف٥٢" in t, t[:500])
    check("فيه التحذير", "ما سجّلوش" in t, t[:600])

    # تقرير الأهل فيه سطر برّه البوت
    rep = plus.parent_report_text(A)
    check("تقرير الأهل فيه برّه", "برّه البوت" in rep, rep[:900])
    rep_c = plus.parent_report_text(C)
    check("تقرير حد من غير تسجيل", "برّه البوت" not in rep_c, rep_c[:900])

    # نافذة زمنية
    import datetime as dt
    old_day = (plus.today() - dt.timedelta(days=20)).isoformat()
    plus.offline_add(C, 5, 300, day=old_day)
    check("٧ أيام مش فيه", plus.class_offline_stats(7)["total"] == 225,
          plus.class_offline_stats(7))
    check("٣٠ يوم فيه", plus.class_offline_stats(30)["total"] == 525,
          plus.class_offline_stats(30))

    h = plus.help_lines()
    check("الدليل فيه classoffline", "/classoffline" in h)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات مذاكرة-الفصل ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
