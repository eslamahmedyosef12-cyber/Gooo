#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار بلاغات الأسئلة + الواجبات في تقرير الأسبوع + إحصائية السؤال (كوريو).

    python tests/qreport_week_test.py
"""
import asyncio
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-qr-")
os.environ["DB_PATH"] = str(Path(TMP) / "qr.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
UID = 9401


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


async def run():
    db.init_db()
    plus.ensure()
    plus.assign_table()
    db.register_user(UID, "طالب", "أولى ثانوي", "معهد", "01000000000")
    db.touch_student(UID, "t", "طالب")

    # ---------- بلاغ سؤال
    msg = plus.report_question(UID, 2, 1)
    check("البلاغ اتسجل", "شكرًا" in msg, msg)
    rows = plus.question_reports()
    check("البلاغ في القائمة", len(rows) == 1 and rows[0]["data"] == "2:1", rows)
    plus.report_question(9402, 2, 1)
    rows = plus.question_reports()
    check("بلاغين من طالبين", rows[0]["n"] == 2 and rows[0]["u"] == 2, rows)

    text = plus.quality_text()
    check("لوحة الجودة فيها البلاغات", "بلاغات الطلاب" in text, text[:400])
    check("لوحة الجودة فيها رقم السؤال", "2:1" in text, text[:400])

    # ---------- إحصائية السؤال 0-based
    db.record_answer(UID, 2, 0, False, "س")   # السؤال الأول (index 0)
    text = plus.question_text(2, 1)
    check("السؤال الأول فيه غلطة واحدة", "1</b> طالب" in text, text[-160:])

    # ---------- الواجبات في تقرير الأسبوع
    before = plus.week_text(UID)
    check("من غير واجبات مفيش سطر", "📝 واجبات" not in before, before[-200:])
    plus.create_assignment(2, 1, 3, (dt.date.today() + dt.timedelta(days=2)).isoformat())
    after = plus.week_text(UID)
    check("تقرير الأسبوع فيه الواجبات", "📝 واجبات" in after, after[-250:])
    check("بيقول معلق من كام", "معلق من" in after, after[-250:])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات بلاغات الأسئلة والواجبات في التقرير ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
