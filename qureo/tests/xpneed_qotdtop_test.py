#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: فاضل كام للترتيب /xpneed + ترتيب سؤال اليوم /qotdtop (كوريو).

    python tests/xpneed_qotdtop_test.py
"""
import asyncio
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-xq-")
os.environ["DB_PATH"] = str(Path(TMP) / "xq.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B, D = 110101, 110102, 110103


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def add_qotd(uid, day, correct):
    with db.connection() as c:
        c.execute("INSERT OR REPLACE INTO px_qotd(user_id,day,level,qidx,opt,correct) "
                  "VALUES(?,?,?,?,?,?)", (uid, day, 2, 0, 1, int(bool(correct))))


async def run():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "أحمد"), (B, "منى"), (D, "سيد")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "01000000000")
        db.touch_student(uid, name, name)

    # ---------- فاضل كام للترتيب
    d = plus.xp_need(A)
    check("فيه نقاط", "points" in d, d)
    check("فيه ترتيب", bool(d["tier"]), d)
    check("فيه المتبقي", "left" in d, d)
    text = plus.xp_need_text(A)
    check("النص فيه النقاط", "نقاطك" in text, text[:300])
    check("النص فيه الترتيب", "ترتيبك" in text, text)

    # بعد نقاط
    for i in range(3):
        plus.award(A, 10, "lesson", "x%d" % i)
    d2 = plus.xp_need(A)
    check("النقاط زادت", d2["points"] >= d["points"], (d, d2))
    text = plus.xp_need_text(A)
    check("النص فيه فاضل", "فاضل" in text or "أعلى ترتيب" in text, text)

    # ---------- ترتيب سؤال اليوم
    rows = plus.qotd_top()
    check("مفيش ترتيب", rows == [], rows)
    text = plus.qotd_top_text()
    check("النص بيطلب سؤال", "/qotd" in text, text[:200])

    t = plus.today()
    for i in range(3):
        add_qotd(A, (t - dt.timedelta(days=i)).isoformat(), i != 1)
    for i in range(2):
        add_qotd(B, (t - dt.timedelta(days=i)).isoformat(), True)
    add_qotd(D, t.isoformat(), False)

    rows = plus.qotd_top()
    check("٣ طلاب", len(rows) == 3, rows)
    check("أحمد الأول بـ٣", rows[0]["uid"] == A and rows[0]["days"] == 3, rows[0])
    check("دقة أحمد ٦٧", rows[0]["pct"] == 67, rows[0])
    check("منى التانية", rows[1]["uid"] == B and rows[1]["pct"] == 100, rows[1])

    text = plus.qotd_top_text(A)
    check("النص فيه أحمد", "أحمد" in text, text)
    check("النص فيه إنت", "إنت" in text, text)
    check("النص فيه الترتيب", "1)" in text, text)

    # ---------- الأوامر
    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    for cmd in ("xpneed", "qotdtop"):
        check("الأمر /%s متسجل" % cmd, any(c and cmd in c for c in handlers), handlers)
    hl = plus.help_lines()
    for cmd in ("/xpneed", "/qotdtop"):
        check("الدليل فيه %s" % cmd, cmd in hl, hl[:200])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الترتيب ونقاط البطولة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
