#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: تحدي اليوم أسبوعيًا /dailyweek + شهادات الفصل /certboard (كوريو).

    python tests/dailyweek_certboard_test.py
"""
import asyncio
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-dc-")
os.environ["DB_PATH"] = str(Path(TMP) / "dc.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B = 80101, 80102


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def add_daily(uid, day, answers, total=5):
    picked = [[1, i] for i in range(total)]
    with db.connection() as c:
        c.execute("INSERT OR REPLACE INTO px_daily(user_id,day,picked,answers) VALUES(?,?,?,?)",
                  (uid, day, json.dumps(picked), json.dumps(answers)))


def add_cert(uid, kind="level", ref="1", code="ABC123"):
    with db.connection() as c:
        c.execute("INSERT INTO px_certs(user_id,kind,ref,code,created) VALUES(?,?,?,?,?)",
                  (uid, kind, ref, code, plus.now().isoformat(timespec="seconds")))


async def run():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "أحمد"), (B, "منى")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "01000000000")
        db.touch_student(uid, name, name)

    # ---------- تحدي اليوم أسبوعيًا
    rows = plus.daily_week(A)
    check("مفيش تحدي", rows == [], rows)
    text = plus.daily_week_text(A)
    check("النص بيطلب بدء", "/daily" in text, text[:200])

    d = plus.today()
    prev = (d - plus.dt.timedelta(days=1)).isoformat()
    prev2 = (d - plus.dt.timedelta(days=2)).isoformat()
    add_daily(A, prev, [1, 1, 1, 1, 1])
    add_daily(A, prev2, [1, 0, 1, 0, 0])
    add_daily(A, d, [1, 1])

    rows = plus.daily_week(A)
    check("٣ أيام", len(rows) == 3, rows)
    check("النهارده مش مكمل", rows[0]["done"] is False and rows[0]["answered"] == 2, rows[0])
    check("امبارح كامل", rows[1]["done"] is True and rows[1]["ok"] == 5, rows[1])
    check("قبله ٢ صح", rows[2]["ok"] == 2, rows[2])

    text = plus.daily_week_text(A)
    check("النص فيه الخلاصة", "خلّصت التحدي" in text, text[:300])
    check("النص فيه ✅", "✅" in text, text)
    check("النص فيه ⏳", "⏳" in text, text)
    check("النص فيه الأيام", prev in text, text)

    # ---------- شهادات الفصل
    rows, total = plus.cert_board()
    check("مفيش شهادات", rows == [] and total == 0, (rows, total))
    text = plus.cert_board_text()
    check("النص بيشجع", "مفيش شهادات" in text, text[:200])

    add_cert(A, ref="1", code="A1")
    add_cert(A, ref="2", code="A2")
    add_cert(B, ref="1", code="B1")

    rows, total = plus.cert_board()
    check("الإجمالي ٣", total == 3, total)
    check("طالبين", len(rows) == 2, rows)
    check("أحمد الأول بـ٢", rows[0]["uid"] == A and rows[0]["n"] == 2, rows[0])
    check("فيه آخر تاريخ", bool(rows[0]["last"]), rows[0])

    text = plus.cert_board_text()
    check("النص فيه أحمد", "أحمد" in text, text)
    check("النص فيه العدد", "3" in text, text)

    # ---------- الأوامر
    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    for cmd in ("dailyweek", "certboard"):
        check("الأمر /%s متسجل" % cmd, any(c and cmd in c for c in handlers), handlers)
    hl = plus.help_lines()
    for cmd in ("/dailyweek", "/certboard"):
        check("الدليل فيه %s" % cmd, cmd in hl, hl[:200])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات تحدي اليوم الأسبوعي وشهادات الفصل ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
