#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار خطة المراجعة /reviewplan (كوريو).

    python tests/review_plan_test.py
"""
import asyncio
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-rvp-")
os.environ["DB_PATH"] = str(Path(TMP) / "rvp.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 9901


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def put_card(level, qidx, due):
    with db.connection() as c:
        c.execute("INSERT OR REPLACE INTO px_srs(user_id,level,qidx,ease,interval_days,"
                  "reps,lapses,due) VALUES(?,?,?,2.5,1,1,0,?)",
                  (U, int(level), int(qidx), due))


async def run():
    db.init_db()
    plus.ensure()
    db.register_user(U, "سلمى", "ثانية ثانوي", "معهد", "01000000000")
    db.touch_student(U, "سلمى", "سلمى")

    today = plus.today()
    iso = today.isoformat()

    # ---------- مفيش بطاقات
    over, week = plus.srs_forecast(U)
    check("مفيش متأخر", over == 0, over)
    check("٧ أيام في التوقع", len(week) == 7, week)
    check("كله صفر", all(n == 0 for _d, n in week), week)
    text = plus.review_plan_text(U)
    check("النص بيشرح الفاضي", "مفيش بطاقات" in text, text[:150])

    # ---------- بطاقات: ٢ متأخرة، ٣ النهارده، ٥ بكرة، ١ بعد يومين
    put_card(1, 0, (today - dt.timedelta(days=2)).isoformat())
    put_card(1, 1, (today - dt.timedelta(days=1)).isoformat())
    for i in range(3):
        put_card(2, i, iso)
    for i in range(5):
        put_card(3, i, (today + dt.timedelta(days=1)).isoformat())
    put_card(4, 0, (today + dt.timedelta(days=2)).isoformat())

    over, week = plus.srs_forecast(U)
    check("متأخر ٢", over == 2, over)
    check("النهارده ٣", week[0][1] == 3, week[0])
    check("بكرة ٥", week[1][1] == 5, week[1])
    check("بعد يومين ١", week[2][1] == 1, week[2])
    check("باقي الأيام صفر", all(n == 0 for _d, n in week[3:]), week[3:])

    text = plus.review_plan_text(U)
    check("فيه تحذير المتأخر", "متأخر عليك" in text and "2" in text, text[:300])
    check("فيه النهارده", "النهارده" in text, text)
    check("فيه بكرة", "بكرة" in text, text)
    check("فيه الإجمالي", "11" in text, text)
    check("فيه أتقل يوم", "أتقل يوم" in text, text)
    check("فيه نصيحة", "💡" in text, text)

    # ---------- الأيام اللي بعد كده بأسماء الأسبوع
    name3 = plus.WEEKDAYS_AR[dt.date.fromisoformat(week[3][0]).weekday()]
    check("اسم اليوم الرابع صح", name3 in text, (name3, text))

    # ---------- التبويب في الشاشة الفاضية
    empty_text, empty_kb = plus._srs_empty(U)
    labels = [b.text for row in empty_kb.inline_keyboard for b in row]
    check("زرار خطة المراجعة موجود", any("خطة المراجعة" in x for x in labels), labels)

    # ---------- الأمر متسجل
    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    check("الأمر /reviewplan متسجل", any(c and "reviewplan" in c for c in handlers), handlers)

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات خطة المراجعة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
