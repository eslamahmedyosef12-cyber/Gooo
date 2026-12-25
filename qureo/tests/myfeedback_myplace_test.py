#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: اقتراحاتي /myfeedback + نتيجة تحديد المستوى /myplace (كوريو).

    python tests/myfeedback_myplace_test.py
"""
import asyncio
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-fp-")
os.environ["DB_PATH"] = str(Path(TMP) / "fp.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 210101


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


async def run():
    db.init_db()
    plus.ensure()
    db.register_user(A, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    db.touch_student(A, "يوسف", "يوسف")

    # ---------- اقتراحاتي
    rows = plus.my_feedback(A)
    check("مفيش اقتراحات", rows == [], rows)
    text = plus.my_feedback_text(A)
    check("النص بيطلب اقتراح", "/feedback" in text, text[:250])

    ok, msg = plus.add_feedback(A, "فكرة: أضف شرح للأسئلة")
    check("الاقتراح اتبعت", ok, msg)

    rows = plus.my_feedback(A)
    check("اقتراح واحد", len(rows) == 1, rows)
    check("فيه النص", "فكرة" in str(rows[0]["body"]), rows[0])

    text = plus.my_feedback_text(A)
    check("النص فيه العدد", "1" in text, text[:300])
    check("النص فيه النص", "شرح" in text, text)
    check("النص فيه النهارده", "النهارده" in text, text)

    # ---------- تحديد المستوى
    d = plus.my_place(A)
    check("مفيش تحديد مستوى", d is None, d)
    text = plus.my_place_text(A)
    check("النص بيطلب الاختبار", "/place" in text, text[:250])

    with db.connection() as c:
        c.execute("INSERT OR REPLACE INTO px_place(user_id,picked,answers,state,result,ts) "
                  "VALUES(?,?,?,?,?,?)",
                  (A, json.dumps([[1, 0], [2, 0], [3, 0]]), json.dumps({"0": 1, "1": 1, "2": 0}),
                   "done", 2, plus.now().isoformat(timespec="seconds")))

    d = plus.my_place(A)
    check("فيه نتيجة", d is not None, d)
    check("٢ صح", d["score"] == 2, d)
    check("٣ أسئلة", d["total"] == 3, d)
    check("المستوى ٢", d["level"] == 2, d)

    text = plus.my_place_text(A)
    check("النص فيه الصح", "2</b> من <b>3" in text, text[:300])
    check("النص فيه المستوى", "المستوى" in text, text)
    check("النص فيه التاريخ", str(d["day"]) in text, text)

    # ---------- الأوامر
    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    for cmd in ("myfeedback", "myplace"):
        check("الأمر /%s متسجل" % cmd, any(c and cmd in c for c in handlers), handlers)
    hl = plus.help_lines()
    for cmd in ("/myfeedback", "/myplace"):
        check("الدليل فيه %s" % cmd, cmd in hl, hl[:200])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات اقتراحاتي وتحديد المستوى ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
