#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: الأيام اللي فوّتت فيها سؤال اليوم /qotdmissed (كوريو).

    python tests/qotdmissed_test.py
"""
import asyncio
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-qm2-")
os.environ["DB_PATH"] = str(Path(TMP) / "qm2.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 130101


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def add_qotd(uid, day):
    with db.connection() as c:
        c.execute("INSERT OR REPLACE INTO px_qotd(user_id,day,level,qidx,opt,correct) "
                  "VALUES(?,?,?,?,?,?)", (uid, day, 2, 0, 1, 1))


async def run():
    db.init_db()
    plus.ensure()
    db.register_user(A, "أحمد", "أولى ثانوي", "معهد", "01000000000")
    db.touch_student(A, "أحمد", "أحمد")

    t = plus.today()

    # ---------- كله فايت
    missed = plus.qotd_missed(A, 7)
    check("٧ أيام فايتة", len(missed) == 7, missed)
    text = plus.qotd_missed_text(A, 7)
    check("النص فيه النسبة", "من" in text, text[:250])
    check("النص فيه فوّتت", "فوّتت" in text, text)

    # ---------- جاوب ٤ أيام من ٧
    for i in range(4):
        add_qotd(A, (t - dt.timedelta(days=i)).isoformat())
    missed = plus.qotd_missed(A, 7)
    check("٣ فايتة", len(missed) == 3, missed)
    check("مش فيهم النهارده", t.isoformat() not in missed, missed)

    text = plus.qotd_missed_text(A, 7)
    check("النص فيه ٤", "4" in text, text[:300])
    check("النص فيه ٣", "3" in text, text)
    check("النص فيه نصيحة", "💡" in text, text)

    # ---------- كله متجاوب
    for i in range(7):
        add_qotd(A, (t - dt.timedelta(days=i)).isoformat())
    missed = plus.qotd_missed(A, 7)
    check("مفيش فايت", missed == [], missed)
    text = plus.qotd_missed_text(A, 7)
    check("النص بيشجع", "مفيش يوم فوّتته" in text, text[:250])

    # ---------- الأوامر
    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    check("الأمر /qotdmissed متسجل",
          any(c and "qotdmissed" in c for c in handlers), handlers)
    hl = plus.help_lines()
    check("الدليل فيه /qotdmissed", "/qotdmissed" in hl, hl[:200])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات أيام سؤال اليوم الفايتة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
