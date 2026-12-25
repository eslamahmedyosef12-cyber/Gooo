#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: تحدياتك المفتوحة /duels + سلاسل في خطر /streakwarn (كوريو).

    python tests/duels_streakwarn_test.py
"""
import asyncio
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-ds-")
os.environ["DB_PATH"] = str(Path(TMP) / "ds.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B, D = 120101, 120102, 120103


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def add_duel(code, host, guest=None, state="waiting"):
    with db.connection() as c:
        c.execute("INSERT INTO px_duel(code,host,guest,state,picked) VALUES(?,?,?,?,?)",
                  (code, host, guest, state, "[]"))


async def run():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "أحمد"), (B, "منى"), (D, "سيد")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "01000000000")
        db.touch_student(uid, name, name)

    # ---------- تحديات مفتوحة
    mine, theirs = plus.my_duels(A)
    check("مفيش تحديات", mine == [] and theirs == [], (mine, theirs))
    text = plus.duels_text(A)
    check("النص بيطلب تحديات", "/duel" in text, text[:200])

    add_duel("AAAAA", A, state="waiting")            # أحمد عملها ومستني
    add_duel("BBBBB", B, A, state="live")            # منى عملتها وأحمد ضيف — مستنية رده
    mine, theirs = plus.my_duels(A)
    check("واحد مستني رده", len(mine) == 1 and mine[0]["code"] == "BBBBB", mine)
    check("واحد مستني صاحبه", len(theirs) == 1 and theirs[0]["code"] == "AAAAA", theirs)

    text = plus.duels_text(A)
    check("النص فيه مستنية ردك", "مستنية ردك" in text, text)
    check("النص فيه الكود", "BBBBB" in text, text)
    check("النص فيه مستنية صاحبك", "مستنية صاحبك" in text, text)

    # منى: هي المضيفة
    mine_b, theirs_b = plus.my_duels(B)
    check("منى مفيش مستني ردها", mine_b == [], mine_b)
    check("منى عندها واحد شغال", len(theirs_b) == 1, theirs_b)

    # ---------- سلاسل في خطر
    yday = (plus.today() - dt.timedelta(days=1)).isoformat()
    with db.connection() as c:
        c.execute("UPDATE students SET last_active=?, streak=? WHERE user_id=?",
                  (yday + "T20:00:00", 5, A))
        c.execute("UPDATE students SET last_active=?, streak=? WHERE user_id=?",
                  (plus.today().isoformat() + "T09:00:00", 2, B))
        c.execute("UPDATE students SET last_active=?, streak=? WHERE user_id=?",
                  ((plus.today() - dt.timedelta(days=4)).isoformat() + "T10:00:00", 0, D))

    rows = plus.streak_warn()
    check("واحد في الخطر", len(rows) == 1, rows)
    check("هو أحمد", rows[0]["uid"] == A and rows[0]["streak"] == 5, rows[0])

    text = plus.streak_warn_text()
    check("النص فيه أحمد", "أحمد" in text, text)
    check("النص فيه السلسلة", "سلسلة 5" in text, text)
    check("النص فيه nudge", "/nudge" in text, text)

    # مفيش حد
    with db.connection() as c:
        c.execute("UPDATE students SET last_active=? WHERE user_id=?",
                  (plus.today().isoformat() + "T21:00:00", A))
    text = plus.streak_warn_text()
    check("النص بيقول مفيش", "مفيش" in text, text[:200])

    # ---------- الأوامر
    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    for cmd in ("duels", "streakwarn"):
        check("الأمر /%s متسجل" % cmd, any(c and cmd in c for c in handlers), handlers)
    hl = plus.help_lines()
    for cmd in ("/duels", "/streakwarn"):
        check("الدليل فيه %s" % cmd, cmd in hl, hl[:200])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات التحديات المفتوحة والسلاسل في الخطر ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
