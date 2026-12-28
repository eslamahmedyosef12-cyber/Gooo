#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: مذاكرة برّه البوت /offline + /offlinestats (كوريو).

    python tests/offline_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-of-")
os.environ["DB_PATH"] = str(Path(TMP) / "of.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 400101
B = 400102


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "سالم٤٩", "أولى ثانوي", "معهد", "01000000051")
    db.touch_student(A, "سالم٤٩", "سالم٤٩")
    db.register_user(B, "بدر٤٩", "أولى ثانوي", "معهد", "01000000052")

    # فاضي في الأول
    txt = plus.offline_stats_text(A)
    check("فاضي", "مسجلتش أي مذاكرة" in txt, txt[:150])

    # تسجيل صحيح
    ok, msg = plus.offline_add(A, 3, 45, "كتاب الفقه")
    check("اتسجل", ok, msg)
    ok2, msg2 = plus.offline_add(A, 3, 30)
    check("اتسجل تاني", ok2, msg2)
    ok3, _m = plus.offline_add(A, 5, 120)
    check("مستوى تاني", ok3)

    # رفض القيم الغلط
    check("صفر مرفوض", plus.offline_add(A, 3, 0)[0] is False)
    check("سبعمية مرفوض", plus.offline_add(A, 3, 700)[0] is False)
    check("حروف مرفوضة", plus.offline_add(A, "س", 10)[0] is False)
    check("مستوى صفر مرفوض", plus.offline_add(A, 0, 10)[0] is False)

    s = plus.offline_stats(A)
    check("الإجمالي ١٩٥", s["total"] == 195, s)
    check("٣ جلسات", s["count"] == 3, s)
    check("مستوى ٣ = ٧٥", s["by_level"].get(3) == 75, s["by_level"])
    check("مستوى ٥ = ١٢٠", s["by_level"].get(5) == 120, s["by_level"])

    txt = plus.offline_stats_text(A)
    check("فيه الإجمالي", "3 ساعة و15 دقيقة" in txt, txt[:400])
    check("فيه المستوى ٥", "المستوى 5" in txt, txt[:600])
    check("فيه أحسن يوم", "أحسن يوم" in txt, txt[:700])

    # النافذة الزمنية
    old = (plus.today() - dt.timedelta(days=40)).isoformat()
    ok4, _ = plus.offline_add(A, 2, 60, "", day=old)
    check("سجل قديم", ok4)
    check("٧ أيام مش فيه القديم", plus.offline_stats(A, 7)["total"] == 195,
          plus.offline_stats(A, 7))
    check("٦٠ يوم فيه القديم", plus.offline_stats(A, 60)["total"] == 255,
          plus.offline_stats(A, 60))

    # حد تاني مش شايف حاجة
    check("عزل الطلاب", plus.offline_stats(B)["total"] == 0, plus.offline_stats(B))

    # صيغة الوقت
    check("hm دقايق", plus._mins_hm(45) == "45 دقيقة", plus._mins_hm(45))
    check("hm ساعة", plus._mins_hm(60) == "1 ساعة", plus._mins_hm(60))
    check("hm ساعة ونص", plus._mins_hm(90) == "1 ساعة و30 دقيقة", plus._mins_hm(90))

    # في الدليل
    h = plus.help_lines()
    check("الدليل فيه offline", "/offline" in h)
    check("الدليل فيه offlinestats", "/offlinestats" in h)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات مذاكرة-برّه-البوت ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
