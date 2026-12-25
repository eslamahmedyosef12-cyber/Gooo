#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: دقة الفصل لكل مستوى /levelstats + ترتيب نقاط الأسبوع /xpboard (كوريو).

    python tests/levelstats_xpboard_test.py
"""
import asyncio
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-lx-")
os.environ["DB_PATH"] = str(Path(TMP) / "lx.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B = 160101, 160102


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def xp_event(uid, day_offset, amount):
    when = plus.now() - dt.timedelta(days=day_offset)
    plus._exec("INSERT INTO px_events(user_id,kind,ts,data) VALUES(?,?,?,?)",
               (uid, "xp", when.isoformat(timespec="seconds"), "xp:+%d" % amount))


async def run():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "أحمد"), (B, "منى")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "01000000000")
        db.touch_student(uid, name, name)

    # ---------- دقة الفصل لكل مستوى
    rows = plus.level_stats()
    check("مفيش مستويات", rows == [], rows)
    text = plus.level_stats_text()
    check("النص بيقول مفيش", "مفيش إجابات" in text, text[:200])

    db.record_answer(A, 2, 0, True, "q")
    db.record_answer(A, 2, 1, False, "q")
    db.record_answer(B, 2, 0, True, "q")
    db.record_answer(A, 3, 0, False, "q")

    rows = plus.level_stats()
    by = {r["level"]: r for r in rows}
    check("مستويين", len(rows) == 2, rows)
    check("مستوى ٢: ٣ إجابات", by[2]["answers"] == 3, by[2])
    check("مستوى ٢: ٦٧٪", int(round(by[2]["acc"])) == 67, by[2])
    check("مستوى ٢: ٢ طلاب", by[2]["students"] == 2, by[2])
    check("مستوى ٣: ٠٪", int(round(by[3]["acc"])) == 0, by[3])

    text = plus.level_stats_text()
    check("النص فيه مستوى", "مستوى 2" in text, text[:400])
    check("النص فيه النسبة", "%" in text, text)
    check("النص فيه الأضعف", "أضعف مستويات" in text, text)

    # ---------- ترتيب نقاط الأسبوع
    rows = plus.xp_board()
    check("مفيش نقاط", rows == [], rows)
    text = plus.xp_board_text()
    check("النص بيطلب نقاط", "/daily" in text, text[:200])

    xp_event(A, 0, 30)
    xp_event(A, 2, 20)
    xp_event(B, 1, 100)
    xp_event(B, 20, 500)   # قديم — برّه الأسبوع

    rows = plus.xp_board()
    check("٢ طلاب", len(rows) == 2, rows)
    check("منى الأول بـ١٠٠", rows[0]["uid"] == B and rows[0]["xp"] == 100, rows)
    check("أحمد ٥٠", rows[1]["uid"] == A and rows[1]["xp"] == 50, rows)

    text = plus.xp_board_text(A)
    check("النص فيه منى", "منى" in text, text)
    check("النص فيه إنت", "إنت" in text, text)
    check("النص فيه نقطة", "نقطة" in text, text)

    # ---------- الأوامر
    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    for cmd in ("levelstats", "xpboard"):
        check("الأمر /%s متسجل" % cmd, any(c and cmd in c for c in handlers), handlers)
    hl = plus.help_lines()
    for cmd in ("/levelstats", "/xpboard"):
        check("الدليل فيه %s" % cmd, cmd in hl, hl[:200])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات دقة المستويات وترتيب النقاط ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
