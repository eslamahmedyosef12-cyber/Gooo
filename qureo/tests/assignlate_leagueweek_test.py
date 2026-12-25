#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: المتأخرين في الواجبات /assignlate + بطولة الأسبوع /leagueweek (كوريو).

    python tests/assignlate_leagueweek_test.py
"""
import asyncio
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-al-")
os.environ["DB_PATH"] = str(Path(TMP) / "al.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B = 200101, 200102


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


async def run():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "أحمد"), (B, "منى")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "01000000000")
        db.touch_student(uid, name, name)

    # ---------- المتأخرين في الواجبات
    rows = plus.assign_late()
    check("مفيش واجبات", rows == [], rows)
    text = plus.assign_late_text()
    check("النص بيقول مفيش", "مفيش واجبات مفتوحة" in text, text[:200])

    a, _msg = plus.create_assignment(2, 1, 2, (plus.today() + dt.timedelta(days=3)).isoformat(),
                                     "واجب")
    rows = plus.assign_late()
    check("واجب واحد", len(rows) == 1, rows)
    check("٢ متأخرين", len(rows[0]["behind"]) == 2, rows[0])
    check("الكل صفر", all(r["done"] == 0 for r in rows[0]["behind"]), rows[0])

    # أحمد خلّص درس واحد من ٢
    db.mark_lesson(A, 2, 1)
    rows = plus.assign_late()
    behind = {r["uid"]: r for r in rows[0]["behind"]}
    check("أحمد ١", behind[A]["done"] == 1, behind)

    text = plus.assign_late_text()
    check("النص فيه الواجب", "واجب #" in text, text[:300])
    check("النص فيه أحمد", "أحمد" in text, text)
    check("النص فيه النسبة", "1/2" in text, text)

    # الكل خلّص
    db.mark_lesson(A, 2, 2)
    db.mark_lesson(B, 2, 1)
    db.mark_lesson(B, 2, 2)
    rows = plus.assign_late()
    check("الكل خلّص", rows[0]["behind"] == [], rows[0])
    text = plus.assign_late_text()
    check("النص بيقول الكل خلّص", "الكل خلّصه" in text, text)

    # ---------- بطولة الأسبوع
    wk = plus.week_key()
    with db.connection() as c:
        c.execute("INSERT OR REPLACE INTO px_league(user_id,week,points) VALUES(?,?,?)",
                  (A, wk, 70))
    d = plus.league_week(A)
    check("نقاط ٧٠", d["now"] == 70, d)
    check("مفيش قبل", d["prev"] == 0, d)
    check("الترتيب ١", d["pos"] == 1, d)
    check("فيه ترتيب", bool(d["tier"]), d)

    text = plus.league_week_text(A)
    check("النص فيه النقاط", "70" in text, text[:300])
    check("النص فيه الترتيب", "ترتيبك" in text, text)
    check("النص فيه فاضل", "فاضل" in text or "أعلى ترتيب" in text, text)

    # الأسبوع اللي فات
    prev = plus.week_key(plus.today() - dt.timedelta(days=7))
    with db.connection() as c:
        c.execute("INSERT OR REPLACE INTO px_league(user_id,week,points) VALUES(?,?,?)",
                  (A, prev, 40))
    d = plus.league_week(A)
    check("قبل ٤٠", d["prev"] == 40, d)
    text = plus.league_week_text(A)
    check("النص فيه الفرق", "الفرق" in text, text)
    check("النص فيه 🔼", "🔼" in text, text)

    # ---------- الأوامر
    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    for cmd in ("assignlate", "leagueweek"):
        check("الأمر /%s متسجل" % cmd, any(c and cmd in c for c in handlers), handlers)
    hl = plus.help_lines()
    for cmd in ("/assignlate", "/leagueweek"):
        check("الدليل فيه %s" % cmd, cmd in hl, hl[:200])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات المتأخرين في الواجبات وبطولة الأسبوع ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
