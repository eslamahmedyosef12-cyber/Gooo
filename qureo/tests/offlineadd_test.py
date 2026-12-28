#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /offlineadd كذا جلسة + /offlinetopics إيه اللي بتذاكره برّه (كوريو).

    python tests/offlineadd_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-oa-")
os.environ["DB_PATH"] = str(Path(TMP) / "oa.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 401001
B = 401002


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "حسن٥٨", "أولى ثانوي", "معهد", "01000000141")
    db.touch_student(A, "حسن٥٨", "حسن٥٨")
    db.register_user(B, "كريم٥٨", "أولى ثانوي", "معهد", "01000000142")

    # كذا جلسة مرة واحدة
    ok, msg = plus.offline_add_many(A, "3:45, 4:30")
    check("اتسجلوا", ok and "2" in msg, msg)
    s = plus.offline_stats(A)
    check("الإجمالي ٧٥", s["total"] == 75, s)
    check("جلستين", s["count"] == 2, s)

    # مسافات بدل نقطتين
    ok, msg = plus.offline_add_many(A, "5 60")
    check("مسافة", ok and plus.offline_stats(A)["total"] == 135, msg)

    # أخطاء جزئية
    ok, msg = plus.offline_add_many(A, "3:30, غلط, 7:س")
    check("جزئي", ok and "1" in msg, msg)
    check("فيه تحذير", "مش فاهمه" in msg, msg)

    # كله غلط
    ok, msg = plus.offline_add_many(A, "غلط")
    check("كله غلط", ok is False, msg)
    ok, msg = plus.offline_add_many(A, "")
    check("فاضي", ok is False, msg)

    # المواضيع
    plus.offline_add(A, 3, 40, "الميراث")
    plus.offline_add(A, 3, 30, "الميراث")
    plus.offline_add(A, 4, 25, "المعادلات")

    topics = plus.offline_topics(A)
    check("موضوعين", len(topics) == 2, topics)
    check("الميراث الأول", topics[0]["src"] == "الميراث", topics)
    check("الميراث ٧٠", topics[0]["minutes"] == 70, topics[0])
    check("جلستين", topics[0]["n"] == 2, topics[0])

    t = plus.offline_topics_text(A)
    check("فيه العنوان", "بتذاكر إيه برّه البوت" in t, t[:200])
    check("فيه الميراث", "الميراث" in t, t[:400])
    check("فيه النسبة", "%" in t, t[:500])

    # حد من غير ملاحظات
    plus.offline_add(B, 3, 20)
    t = plus.offline_topics_text(B)
    check("من غير ملاحظات", "مسجلتش ملاحظات" in t, t[:200])

    h = plus.help_lines()
    check("الدليل فيه offlineadd", "/offlineadd" in h)
    check("الدليل فيه offlinetopics", "/offlinetopics" in h)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات تسجيل-جلسات-متعددة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
