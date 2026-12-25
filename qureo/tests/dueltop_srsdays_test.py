#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: أبطال التحديات /dueltop + مراجعة البطاقات يوميًا /srsdays (كوريو).

    python tests/dueltop_srsdays_test.py
"""
import asyncio
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-dt-")
os.environ["DB_PATH"] = str(Path(TMP) / "dt.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B, D = 140101, 140102, 140103


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def add_duel(code, host, guest, hs, gs, state="done"):
    with db.connection() as c:
        c.execute("INSERT INTO px_duel(code,host,guest,picked,state,host_score,guest_score) "
                  "VALUES(?,?,?,?,?,?,?)", (code, host, guest, "[]", state, hs, gs))


def srs_event(uid, day_offset, kind="srs_answer"):
    when = plus.now() - dt.timedelta(days=day_offset)
    plus._exec("INSERT INTO px_events(user_id,kind,ts,data) VALUES(?,?,?,?)",
               (uid, kind, when.isoformat(timespec="seconds"), "ok"))


async def run():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "أحمد"), (B, "منى"), (D, "سيد")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "01000000000")
        db.touch_student(uid, name, name)

    # ---------- أبطال التحديات
    rows = plus.duel_top()
    check("مفيش تحديات", rows == [], rows)
    text = plus.duel_top_text()
    check("النص بيطلب تحدي", "/duel" in text, text[:200])

    add_duel("C1", A, B, 5, 3)      # أحمد كسب
    add_duel("C2", B, A, 4, 2)      # منى كسبت
    add_duel("C3", A, D, 3, 3)      # تعادل — مش بيتحسب
    add_duel("C4", B, D, 5, 1)      # منى كسبت
    add_duel("C5", A, D, 0, 0, state="live")   # لسه شغال — مش بيتحسب

    rows = plus.duel_top()
    by = {r["uid"]: r for r in rows}
    check("منى الأول بـ٢", rows[0]["uid"] == B and rows[0]["wins"] == 2, rows)
    check("أحمد فوز واحد", by[A]["wins"] == 1, by[A])
    check("أحمد لعب ٣", by[A]["played"] == 3, by[A])
    check("سيد صفر فوز", by.get(D, {}).get("wins", 0) == 0, by.get(D))

    text = plus.duel_top_text(A)
    check("النص فيه منى", "منى" in text, text)
    check("النص فيه إنت", "إنت" in text, text)
    check("النص فيه فوز", "فوز" in text, text)

    # ---------- مراجعة البطاقات يوميًا
    rows = plus.srs_days(A, 7)
    check("٧ أيام", len(rows) == 7, rows)
    check("كله صفر", all(r["n"] == 0 for r in rows), rows)
    text = plus.srs_days_text(A, 7)
    check("النص بيطلب cards", "/cards" in text, text[:200])

    srs_event(A, 0, "srs_answer")
    srs_event(A, 0, "srs_grade")
    srs_event(A, 2, "srs_answer")
    srs_event(A, 3, "note")   # مش مراجعة بطاقة

    rows = plus.srs_days(A, 7)
    check("النهارده ٢", rows[-1]["n"] == 2, rows[-1])
    check("قبل يومين ١", rows[-3]["n"] == 1, rows[-3])
    check("إجمالي ٣", sum(r["n"] for r in rows) == 3, rows)

    text = plus.srs_days_text(A, 7)
    check("النص فيه الإجمالي", "3" in text, text[:400])
    check("النص فيه البار", "█" in text, text)
    check("النص فيه يومين", "2" in text, text)

    # ---------- الأوامر
    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    for cmd in ("dueltop", "srsdays"):
        check("الأمر /%s متسجل" % cmd, any(c and cmd in c for c in handlers), handlers)
    hl = plus.help_lines()
    for cmd in ("/dueltop", "/srsdays"):
        check("الدليل فيه %s" % cmd, cmd in hl, hl[:200])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات أبطال التحديات ومراجعة البطاقات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
