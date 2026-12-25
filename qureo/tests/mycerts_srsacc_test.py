#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: شهاداتي /mycerts + دقة بطاقاتي /srsacc (كوريو).

    python tests/mycerts_srsacc_test.py
"""
import asyncio
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-ms-")
os.environ["DB_PATH"] = str(Path(TMP) / "ms.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 170101


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def add_cert(uid, kind, ref, code):
    with db.connection() as c:
        c.execute("INSERT INTO px_certs(user_id,kind,ref,code,created) VALUES(?,?,?,?,?)",
                  (uid, kind, ref, code, plus.now().isoformat(timespec="seconds")))


def srs_card(uid, level, qidx, reps, lapses):
    with db.connection() as c:
        c.execute("INSERT OR REPLACE INTO px_srs(user_id,level,qidx,reps,lapses,due,last) "
                  "VALUES(?,?,?,?,?,?,?)",
                  (uid, level, qidx, reps, lapses, plus.today().isoformat(),
                   plus.today().isoformat()))


async def run():
    db.init_db()
    plus.ensure()
    db.register_user(A, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    db.touch_student(A, "يوسف", "يوسف")

    # ---------- شهاداتي
    rows = plus.my_certs(A)
    check("مفيش شهادات", rows == [], rows)
    text = plus.my_certs_text(A)
    check("النص بيشجع", "/certnext" in text, text[:200])

    add_cert(A, "level", "2", "ABC12")
    add_cert(A, "course", "all", "XYZ99")

    rows = plus.my_certs(A)
    check("شهادتين", len(rows) == 2, rows)
    check("فيه النوع", any(r["label"] == "مستوى" for r in rows), rows)
    check("فيه الكود", any(r["code"] == "ABC12" for r in rows), rows)

    text = plus.my_certs_text(A)
    check("النص فيه العدد", "2" in text, text[:300])
    check("النص فيه الكود", "ABC12" in text, text)
    check("النص فيه النوع", "مستوى" in text, text)

    # ---------- دقة البطاقات
    rows = plus.srs_accuracy(A)
    check("مفيش مراجعات", rows == [], rows)
    text = plus.srs_acc_text(A)
    check("النص بيطلب cards", "/cards" in text, text[:200])

    srs_card(A, 2, 0, 3, 1)
    srs_card(A, 2, 1, 2, 0)
    srs_card(A, 3, 0, 0, 2)

    rows = plus.srs_accuracy(A)
    by = {r["level"]: r for r in rows}
    check("مستويين", len(rows) == 2, rows)
    check("مستوى ٢: ٥ صح من ٦", by[2]["reps"] == 5 and by[2]["lapses"] == 1, by[2])
    check("مستوى ٢: ٨٣٪", int(round(by[2]["acc"])) == 83, by[2])
    check("مستوى ٣: ٠٪", int(round(by[3]["acc"])) == 0, by[3])
    check("الأضعف الأول", rows[0]["level"] == 3, rows)

    text = plus.srs_acc_text(A)
    check("النص فيه الإجمالي", "إجمالي" in text, text[:300])
    check("النص فيه مستوى", "مستوى" in text, text)
    check("النص فيه النصيحة", "/levelready 3" in text, text)

    # ---------- الأوامر
    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    for cmd in ("mycerts", "srsacc"):
        check("الأمر /%s متسجل" % cmd, any(c and cmd in c for c in handlers), handlers)
    hl = plus.help_lines()
    for cmd in ("/mycerts", "/srsacc"):
        check("الدليل فيه %s" % cmd, cmd in hl, hl[:200])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات شهاداتي ودقة البطاقات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
