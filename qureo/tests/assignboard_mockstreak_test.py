#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: لوحة الواجبات /assignboard + سلسلة المحاكاة /mockstreak (كوريو).

    python tests/assignboard_mockstreak_test.py
"""
import asyncio
import datetime as dt
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-am-")
os.environ["DB_PATH"] = str(Path(TMP) / "am.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B = 90101, 90102


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def make_mock(uid, day_offset, done=True):
    when = plus.now() - dt.timedelta(days=day_offset)
    with db.connection() as c:
        c.execute("INSERT INTO px_mock(user_id,picked,answers,started,deadline,state,score,total) "
                  "VALUES(?,?,?,?,?,?,?,?)",
                  (uid, json.dumps([[2, 0]]), json.dumps({"0": 0}),
                   when.isoformat(timespec="seconds"),
                   when.isoformat(timespec="seconds"),
                   "done" if done else "live", 1, 1))


async def run():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "أحمد"), (B, "منى")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "01000000000")
        db.touch_student(uid, name, name)

    # ---------- لوحة الواجبات
    rows = plus.assign_board()
    check("مفيش واجبات", rows == [], rows)
    text = plus.assign_board_text()
    check("النص بيطلب واجب", "/assign" in text, text[:200])

    a, _msg = plus.create_assignment(2, 1, 2, (plus.today() + dt.timedelta(days=3)).isoformat(),
                                     "واجب تجريبي")
    check("الواجب اتكريت", a is not None, (a, _msg))
    rows = plus.assign_board()
    check("واجب واحد", len(rows) == 1, rows)
    check("دروسه ٢", rows[0]["lessons"] == 2, rows[0])
    check("فاضل ٣ أيام", rows[0]["left"] == 3, rows[0])
    check("محدش خلّص", rows[0]["finished"] == 0 and rows[0]["students"] == 2, rows[0])

    text = plus.assign_board_text()
    check("النص فيه الواجب", "واجب #" in text, text[:300])
    check("النص فيه الموعد", "فاضل" in text, text)
    check("النص فيه التقدم", "خلّص: 0 من 2" in text, text)

    # ---------- سلسلة المحاكاة
    s = plus.mock_streak(A)
    check("مفيش محاكاة", s["days"] == 0 and s["streak"] == 0, s)
    text = plus.mock_streak_text(A)
    check("النص بيطلب محاكاة", "/mock" in text, text[:200])

    make_mock(A, 0)
    make_mock(A, 1)
    make_mock(A, 2)
    make_mock(A, 3, done=False)   # مش مكتملة — مش بتتحسب

    s = plus.mock_streak(A)
    check("٣ أيام", s["days"] == 3, s)
    check("سلسلة ٣", s["streak"] == 3, s)
    check("النهارده تمام", s["today"] is True, s)

    text = plus.mock_streak_text(A)
    check("النص فيه السلسلة", "3" in text, text[:300])
    check("النص فيه تمام", "عملت محاكاة النهارده" in text, text)

    # انقطاع
    make_mock(B, 5)
    make_mock(B, 0)
    s = plus.mock_streak(B)
    check("سلسلة ١ لمنى", s["streak"] == 1, s)
    check("أطول ١", s["best"] == 1, s)

    # ---------- الأوامر
    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    for cmd in ("assignboard", "mockstreak"):
        check("الأمر /%s متسجل" % cmd, any(c and cmd in c for c in handlers), handlers)
    hl = plus.help_lines()
    for cmd in ("/assignboard", "/mockstreak"):
        check("الدليل فيه %s" % cmd, cmd in hl, hl[:200])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات لوحة الواجبات وسلسلة المحاكاة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
