#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار لوحة أطول السلاسل /topstreak (كوريو).

    python tests/streak_board_test.py
"""
import asyncio
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-streak-")
os.environ["DB_PATH"] = str(Path(TMP) / "streak.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B, C, D = 9811, 9812, 9813, 9814


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def set_streak(uid, streak, best):
    with db.connection() as c:
        c.execute("UPDATE students SET streak=?, best_streak=? WHERE user_id=?",
                  (int(streak), int(best), uid))


async def run():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "أحمد"), (B, "منى"), (C, "سامي"), (D, "هدى")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "01000000000")
        db.touch_student(uid, name, name)

    # ---------- مفيش سلاسل
    rows, total = plus.streak_board()
    check("مفيش حد عنده سلسلة", rows == [] and total == 0, (rows, total))
    text = plus.streak_board_text()
    check("النص بيشرح الحالة", "مفيش حد" in text, text[:150])

    # ---------- ثلاث طلاب بسلاسل مختلفة وواحد صفر
    set_streak(A, 12, 20)
    set_streak(B, 30, 30)
    set_streak(C, 5, 5)
    set_streak(D, 0, 9)

    rows, total = plus.streak_board()
    check("تلاتة في اللوحة", len(rows) == 3, rows)
    check("العدد الكلي ٣", total == 3, total)
    check("منى الأولى (٣٠)", rows[0]["user_id"] == B and int(rows[0]["streak"]) == 30, rows[0])
    check("أحمد التاني (١٢)", rows[1]["user_id"] == A, rows[1])
    check("سامي التالت (٥)", rows[2]["user_id"] == C, rows[2])
    check("هدى مش في اللوحة", all(r["user_id"] != D for r in rows), rows)

    text = plus.streak_board_text(B)
    check("النص فيه منى", "منى" in text, text[:300])
    check("النص فيه ٣٠", "30" in text, text[:300])
    check("النص فيه أفضل رقم لأحمد", "أفضل 20" in text, text[:400])
    check("النص فيه سلسلتك", "سلسلتك" in text and "30" in text.split("سلسلتك")[1], text[-300:])
    check("النص فيه العدد الكلي", "3" in text, text)
    check("النص فيه ميدالية", "🥇" in text, text[:200])

    # ---------- واحد بس عنده سلسلة
    set_streak(A, 0, 20)
    set_streak(B, 0, 30)
    set_streak(C, 1, 5)
    rows, total = plus.streak_board()
    check("واحد بس", len(rows) == 1 and rows[0]["user_id"] == C and total == 1, (rows, total))
    text = plus.streak_board_text(C)
    check("بيشجعه يكمل", "سلسلتك" in text, text[-200:])

    # ---------- الأمر متسجل
    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    check("الأمر /topstreak متسجل", any(c and "topstreak" in c for c in handlers), handlers)

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات لوحة السلاسل ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
