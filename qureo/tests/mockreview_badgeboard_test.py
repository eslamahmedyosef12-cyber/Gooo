#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار مراجعة آخر محاكاة /mockreview ولوحة الأوسمة /badgeboard (كوريو).

    python tests/mockreview_badgeboard_test.py
"""
import asyncio
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-mv-")
os.environ["DB_PATH"] = str(Path(TMP) / "mv.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import content as C  # noqa: E402
import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B = 10101, 10102


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def make_mock(uid, picked, answers, score, total, state="done"):
    with db.connection() as c:
        c.execute("INSERT INTO px_mock(user_id,picked,answers,started,deadline,state,score,total) "
                  "VALUES(?,?,?,?,?,?,?,?)",
                  (uid, json.dumps(picked), json.dumps(answers),
                   plus.today().isoformat() + "T10:00:00", plus.today().isoformat() + "T10:20:00",
                   state, score, total))


async def run():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "أحمد"), (B, "منى")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "01000000000")
        db.touch_student(uid, name, name)

    # ---------- مفيش محاكاة
    data, total = plus.mock_review(A)
    check("مفيش مراجعة", data is None and total == 0, (data, total))
    text = plus.mock_review_text(A)
    check("النص بيشرح", "لسه ما خلصتش" in text, text[:150])

    # ---------- محاكاة بأسئلة غلط
    q1 = C.level(2)["quiz"][0]
    q2 = C.level(2)["quiz"][1]
    a1 = int(q1.get("answer", 0) or 0)
    a2 = int(q2.get("answer", 0) or 0)
    wrong2 = (a2 + 1) % len(q2["options"])
    make_mock(A, [[2, 0], [2, 1]], {"0": a1, "1": wrong2}, 1, 2)

    data, total = plus.mock_review(A)
    check("في بيانات", data is not None and total == 2, (data, total))
    check("سؤال غلط واحد", len(data["wrong"]) == 1, data["wrong"])
    check("الغلط هو التاني", data["wrong"][0]["qidx"] == 1, data["wrong"][0])
    check("الإجابة الصح مسجلة", data["wrong"][0]["answer"] == a2, data["wrong"][0])
    check("النتيجة", data["score"] == 1 and data["total"] == 2, data)

    text = plus.mock_review_text(A)
    check("النص فيه النتيجة", "1/2" in text, text[:300])
    check("النص فيه غلطت", "غلطت في" in text, text)
    check("النص فيه الصح", "الصح" in text, text)
    check("النص فيه نص السؤال", str(q2["q"])[:20] in text, text[:500])

    # ---------- محاكاة كلها صح
    make_mock(A, [[2, 0], [2, 1]], {"0": a1, "1": a2}, 2, 2)
    text = plus.mock_review_text(A)
    check("كلها صح", "كل الأسئلة صح" in text, text[:200])

    # ---------- محاكاة مش مكتملة مش بتتحسب
    make_mock(A, [[2, 0]], {}, 0, 1, state="live")
    data, total = plus.mock_review(A)
    check("آخر محاكاة مكتملة", data["total"] == 2, data)

    # ---------- لوحة الأوسمة
    rows, tot, holders = plus.badge_board()
    check("مفيش أوسمة", rows == [] and tot == 0, (rows, tot))
    text = plus.badge_board_text()
    check("النص بيشجع", "لسه مفيش حد" in text, text[:150])

    for code in ("first_lesson", "streak3", "xp100"):
        with db.connection() as c:
            c.execute("INSERT OR REPLACE INTO px_badges(user_id,code) VALUES(?,?)", (A, code))
    for code in ("first_lesson",):
        with db.connection() as c:
            c.execute("INSERT OR REPLACE INTO px_badges(user_id,code) VALUES(?,?)", (B, code))

    rows, tot, holders = plus.badge_board()
    check("٢ في اللوحة", len(rows) == 2, rows)
    check("الإجمالي ٤", tot == 4, tot)
    check("٢ عندهم أوسمة", holders == 2, holders)
    check("أحمد الأول بـ٣", int(rows[0]["user_id"]) == A and int(rows[0]["n"]) == 3, rows[0])

    text = plus.badge_board_text(A)
    check("النص فيه أحمد", "أحمد" in text, text[:300])
    check("النص فيه أنت", "أنت" in text, text)
    check("النص فيه الإجمالي", "إجمالي الأوسمة" in text, text)
    check("النص فيه أوسمتك", "أوسمتك" in text, text)

    # ---------- الأوامر
    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    check("الأمر /mockreview متسجل", any(c and "mockreview" in c for c in handlers), handlers)
    check("الأمر /badgeboard متسجل", any(c and "badgeboard" in c for c in handlers), handlers)

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات مراجعة المحاكاة ولوحة الأوسمة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
