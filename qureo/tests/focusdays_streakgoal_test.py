#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: تركيزك يوم بيوم /focusdays + هدف السلسلة /streakgoal (كوريو).

    python tests/focusdays_streakgoal_test.py
"""
import asyncio
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-fs-")
os.environ["DB_PATH"] = str(Path(TMP) / "fs.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 180101


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def focus_row(uid, day_offset, minutes, state="done"):
    when = plus.now() - dt.timedelta(days=day_offset)
    plus._exec("INSERT INTO px_focus(user_id,minutes,started,ends,state) VALUES(?,?,?,?,?)",
               (uid, minutes, when.isoformat(timespec="seconds"),
                when.isoformat(timespec="seconds"), state))


async def run():
    db.init_db()
    plus.ensure()
    db.register_user(A, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    db.touch_student(A, "يوسف", "يوسف")

    # ---------- تركيزك يوم بيوم
    rows = plus.focus_days(A, 7)
    check("٧ أيام", len(rows) == 7, rows)
    check("كله صفر", all(r["min"] == 0 for r in rows), rows)
    text = plus.focus_days_text(A, 7)
    check("النص بيطلب جلسة", "/focus" in text, text[:200])

    focus_row(A, 0, 25)
    focus_row(A, 0, 15)
    focus_row(A, 2, 50)
    focus_row(A, 1, 30, state="live")   # مش مكتملة — مش بتتحسب

    rows = plus.focus_days(A, 7)
    check("النهارده ٤٠", rows[-1]["min"] == 40, rows[-1])
    check("قبل يومين ٥٠", rows[-3]["min"] == 50, rows[-3])
    check("امبارح صفر", rows[-2]["min"] == 0, rows[-2])

    text = plus.focus_days_text(A, 7)
    check("النص فيه الإجمالي", "90" in text, text[:400])
    check("النص فيه البار", "█" in text, text)
    check("النص فيه يومين", "2" in text, text)
    check("النص فيه fgoal", "/fgoal" in text, text)

    # ---------- هدف السلسلة
    check("مفيش هدف", plus.get_streak_goal(A) == 0, plus.get_streak_goal(A))
    text = plus.streak_goal_text(A)
    check("النص بيطلب هدف", "/streakgoal 10" in text, text[:250])

    ok, msg = plus.set_streak_goal(A, "x")
    check("رقم غلط مرفوض", not ok, msg)
    ok, msg = plus.set_streak_goal(A, 2)
    check("هدف صغير مرفوض", not ok, msg)
    ok, msg = plus.set_streak_goal(A, 10)
    check("الهدف اتحدد", ok and plus.get_streak_goal(A) == 10, msg)

    with db.connection() as c:
        c.execute("UPDATE students SET streak=4, best_streak=7 WHERE user_id=?", (A,))
    text = plus.streak_goal_text(A)
    check("النص فيه التقدم", "4</b> من <b>10" in text, text[:300])
    check("النص فيه فاضل", "فاضل" in text, text)
    check("النص فيه الأفضل", "أفضل سلسلة" in text, text)

    with db.connection() as c:
        c.execute("UPDATE students SET streak=12 WHERE user_id=?", (A,))
    text = plus.streak_goal_text(A)
    check("النص بيقول وصلت", "وصلت هدفك" in text, text)

    # ---------- الأوامر
    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    for cmd in ("focusdays", "streakgoal"):
        check("الأمر /%s متسجل" % cmd, any(c and cmd in c for c in handlers), handlers)
    hl = plus.help_lines()
    for cmd in ("/focusdays", "/streakgoal"):
        check("الدليل فيه %s" % cmd, cmd in hl, hl[:200])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات تركيز الأيام وهدف السلسلة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
