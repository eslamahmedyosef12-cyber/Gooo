#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: سلسلة سؤال اليوم /qotdstreak + أصعب الأسئلة /hardtopics (كوريو).

    python tests/qotdstreak_hardtopics_test.py
"""
import asyncio
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-qh-")
os.environ["DB_PATH"] = str(Path(TMP) / "qh.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import content as C  # noqa: E402
import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U, V = 50101, 50102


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


def add_attempt(uid, level, question, correct):
    with db.connection() as c:
        c.execute("INSERT INTO attempts(user_id,level,question,correct) VALUES(?,?,?,?)",
                  (uid, level, question, int(bool(correct))))


async def run():
    db.init_db()
    plus.ensure()
    for uid, name in ((U, "يوسف"), (V, "هالة")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "01000000000")
        db.touch_student(uid, name, name)

    # ---------- سلسلة سؤال اليوم
    s = plus.qotd_streak(U)
    check("مفيش سلسلة", s["streak"] == 0 and s["days"] == 0, s)
    text = plus.qotd_streak_text(U)
    check("النص بيشجع", "/qotd" in text, text[:200])

    t = plus.today()
    add_qotd(U, (t - dt.timedelta(days=2)).isoformat(), True)
    add_qotd(U, (t - dt.timedelta(days=1)).isoformat(), False)
    add_qotd(U, t.isoformat(), True)
    s = plus.qotd_streak(U)
    check("٣ أيام", s["days"] == 3, s)
    check("سلسلة ٣", s["streak"] == 3, s)
    check("صح ٢", s["right"] == 2, s)
    check("جاوب النهارده", s["today"] == 1, s)

    text = plus.qotd_streak_text(U)
    check("النص فيه السلسلة", "3" in text, text[:300])
    check("النص فيه صح", "جاوبت سؤال النهارده صح" in text, text)

    # انقطاع يوم
    add_qotd(V, (t - dt.timedelta(days=3)).isoformat(), True)
    add_qotd(V, t.isoformat(), True)
    s = plus.qotd_streak(V)
    check("سلسلة ١", s["streak"] == 1, s)
    check("أطول ١", s["best"] == 1, s)

    # لسه ما جاوبش النهارده
    with db.connection() as c:
        c.execute("DELETE FROM px_qotd WHERE user_id=? AND day=?", (U, t.isoformat()))
    s = plus.qotd_streak(U)
    check("سلسلة بتكمل من إمبارح", s["streak"] == 2, s)
    check("النهارده None", s["today"] is None, s)
    text = plus.qotd_streak_text(U)
    check("النص بينبه", "لسه" in text, text)

    # ---------- أصعب الأسئلة
    check("مفيش أسئلة صعبة", plus.hardest_questions_for(U) == [], plus.hardest_questions_for(U))
    text = plus.hardest_questions_text(U)
    check("النص بيشرح", "مفيش محاولات غلط" in text, text[:200])

    add_attempt(U, 2, "سؤال ألف", False)
    add_attempt(U, 2, "سؤال ألف", False)
    add_attempt(U, 2, "سؤال ألف", True)
    add_attempt(U, 3, "سؤال باء", False)
    add_attempt(U, 3, "سؤال جيم", True)
    add_attempt(U, 3, "سؤال جيم", True)

    rows = plus.hardest_questions_for(U)
    check("سؤالين", len(rows) == 2, rows)
    check("ألف الأول", rows[0]["q"] == "سؤال ألف", rows)
    check("غلط ٢ من ٣", rows[0]["wrong"] == 2 and rows[0]["n"] == 3, rows[0])
    check("اللي كله صح مش موجود", all(r["q"] != "سؤال جيم" for r in rows), rows)

    text = plus.hardest_questions_text(U)
    check("النص فيه السؤال", "سؤال ألف" in text, text)
    check("النص فيه العدد", "غلط 2 من 3" in text, text)
    check("النص فيه drill", "/drill" in text, text)

    # ---------- الأوامر
    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    for cmd in ("qotdstreak", "hardtopics"):
        check("الأمر /%s متسجل" % cmd, any(c and cmd in c for c in handlers), handlers)
    hl = plus.help_lines()
    for cmd in ("/qotdstreak", "/hardtopics"):
        check("الدليل فيه %s" % cmd, cmd in hl, hl[:200])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات سلسلة سؤال اليوم وأصعب الأسئلة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
