#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: أسبوع الطلاب /studentweek + سلسلة الفصل /classstreak (كوريو).

    python tests/studentweek_classstreak_test.py
"""
import asyncio
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-sc-")
os.environ["DB_PATH"] = str(Path(TMP) / "sc.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B, D = 70101, 70102, 70103


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def xp_event(uid, day_offset, amount=10):
    when = plus.now() - dt.timedelta(days=day_offset)
    plus._exec("INSERT INTO px_events(user_id,kind,ts,data) VALUES(?,?,?,?)",
               (uid, "xp", when.isoformat(timespec="seconds"), "xp:+%d" % amount))


async def run():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "أحمد"), (B, "منى"), (D, "سيد")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "01000000000")
        db.touch_student(uid, name, name)

    # ---------- أسبوع الطلاب
    rows = plus.student_week(7)
    check("٣ طلاب", len(rows) == 3, rows)
    check("كله صفر", all(r["lessons"] == 0 and r["xp"] == 0 for r in rows), rows)
    text = plus.student_week_text(7)
    check("النص فيه العدد", "نشطوا" in text, text[:300])
    check("النص فيه اللي ما اشتغلوش", "ما اشتغلوش" in text, text[:400])

    # أحمد نشط النهارده، منى من ٣ أيام، سيد قديم
    db.mark_lesson(A, 1, 1)
    xp_event(A, 0, 30)
    xp_event(B, 2, 15)
    xp_event(D, 20, 50)

    rows = plus.student_week(7)
    by = {r["uid"]: r for r in rows}
    check("أحمد عنده درس", by[A]["lessons"] == 1, by[A])
    check("أحمد ٣٠ XP", by[A]["xp"] == 30, by[A])
    check("منى ١٥ XP", by[B]["xp"] == 15, by[B])
    check("سيد صفر (قديم)", by[D]["xp"] == 0, by[D])
    check("الترتيب: أحمد الأول", rows[0]["uid"] == A, rows)

    text = plus.student_week_text(7)
    check("النص فيه أحمد", "أحمد" in text, text)
    check("النص فيه سيد في الخاملين", "سيد" in text, text[:500])
    check("النص فيه درس", "درس" in text, text)

    # ---------- سلسلة الفصل
    s = plus.class_streak()
    check("سلسلة موجودة", s["streak"] >= 1, s)
    check("النهارده فيه نشاط", s["today"] is True, s)
    text = plus.class_streak_text()
    check("النص فيه السلسلة", "يوم ورا بعض" in text, text[:300])
    check("النص فيه الأطول", "أطول سلسلة" in text, text)
    check("النص فيه النهارده", "النهارده فيه نشاط" in text, text)

    # سلسلة ٣ أيام: نشاط امبارح وقبله
    xp_event(A, 1, 5)
    xp_event(B, 2, 5)
    s = plus.class_streak()
    check("سلسلة ٣", s["streak"] == 3, s)
    check("أطول ٣", s["best"] >= 3, s)

    # مفيش نشاط النهارده
    for r in plus._all("SELECT rowid AS rid, ts FROM px_events"):
        if plus._local_day_of(str(r["ts"])) == plus.today():
            plus._exec("DELETE FROM px_events WHERE rowid=?", (int(r["rid"]),))
    s = plus.class_streak()
    check("لسه النهارده False", s["today"] is False, s)
    check("السلسلة بتكمل من إمبارح", s["streak"] == 2, s)
    text = plus.class_streak_text()
    check("النص بينبه", "لسه مفيش نشاط" in text, text)

    # ---------- الأوامر
    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    for cmd in ("studentweek", "classstreak"):
        check("الأمر /%s متسجل" % cmd, any(c and cmd in c for c in handlers), handlers)
    hl = plus.help_lines()
    for cmd in ("/studentweek", "/classstreak"):
        check("الدليل فيه %s" % cmd, cmd in hl, hl[:200])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات أسبوع الطلاب وسلسلة الفصل ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
