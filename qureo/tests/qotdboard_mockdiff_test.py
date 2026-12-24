#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: لوحة سؤال اليوم /qotdboard + فرق المحاكاة /mockdiff (كوريو).

    python tests/qotdboard_mockdiff_test.py
"""
import asyncio
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-qm-")
os.environ["DB_PATH"] = str(Path(TMP) / "qm.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import content as C  # noqa: E402
import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B, D = 40101, 40102, 40103


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def make_mock(uid, picked, answers, score, total):
    with db.connection() as c:
        c.execute("INSERT INTO px_mock(user_id,picked,answers,started,deadline,state,score,total) "
                  "VALUES(?,?,?,?,?,?,?,?)",
                  (uid, json.dumps(picked), json.dumps(answers),
                   plus.today().isoformat() + "T10:00:00",
                   plus.today().isoformat() + "T10:20:00", "done", score, total))


async def run():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "أحمد"), (B, "منى"), (D, "سيد")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "01000000000")
        db.touch_student(uid, name, name)

    lv, qi, q = plus.qotd_pick()
    check("سؤال اليوم موجود", q is not None, (lv, qi))

    # ---------- لوحة سؤال اليوم
    board = plus.qotd_board()
    check("٣ طلاب", board["total"] == 3, board["total"])
    check("محدش جاوب", len(board["answered"]) == 0 and len(board["missing"]) == 3, board)
    text = plus.qotd_board_text()
    check("النص فيه العدد", "جاوبوا" in text and "0" in text, text[:300])
    check("النص فيه أسماء اللي ما جاوبوش", "أحمد" in text, text[:400])

    right = int(q.get("answer", 0) or 0)
    wrong = (right + 1) % max(1, len(q.get("options") or []))
    plus.qotd_submit(A, right)
    plus.qotd_submit(B, wrong)

    board = plus.qotd_board()
    check("٢ جاوبوا", len(board["answered"]) == 2, board["answered"])
    check("واحد صح", board["right"] == 1, board)
    check("واحد لسه", len(board["missing"]) == 1 and board["missing"][0]["uid"] == D,
          board["missing"])

    text = plus.qotd_board_text()
    check("النص فيه صح", "صح <b>1</b>" in text, text[:400])
    check("النص فيه ✅", "✅" in text, text)
    check("النص فيه ❌", "❌" in text, text)
    check("النص فيه سيد", "سيد" in text, text[:500])

    # ---------- فرق المحاكاة
    check("مفيش مقارنة", plus.mock_diff(A) is None, plus.mock_diff(A))
    text = plus.mock_diff_text(A)
    check("النص بيطلب محاكاتين", "محاكاتين" in text, text[:200])

    q20 = C.level(2)["quiz"][0]
    q21 = C.level(2)["quiz"][1]
    a20 = int(q20.get("answer", 0) or 0)
    a21 = int(q21.get("answer", 0) or 0)
    w21 = (a21 + 1) % len(q21["options"])

    # القديمة: ١/٢
    make_mock(A, [[2, 0], [2, 1]], {"0": a20, "1": w21}, 1, 2)
    # الجديدة: ٢/٢
    make_mock(A, [[2, 0], [2, 1]], {"0": a20, "1": a21}, 2, 2)

    d = plus.mock_diff(A)
    check("في مقارنة", d is not None, d)
    check("الأخيرة ٢/٢", d["now"]["score"] == 2 and d["now"]["total"] == 2, d["now"])
    check("القديمة ١/٢", d["prev"]["score"] == 1, d["prev"])
    check("الفرق +٥٠", int(round(d["diff"])) == 50, d["diff"])
    check("مستوى واحد", len(d["levels"]) == 1, d["levels"])
    check("دلتا المستوى +١", d["levels"][0]["delta"] == 1, d["levels"][0])

    text = plus.mock_diff_text(A)
    check("النص فيه الفرق", "+50" in text, text[:400])
    check("النص فيه السهم", "🔼" in text, text)
    check("النص فيه المستوى", "مستوى 2" in text, text)

    # تدهور
    make_mock(A, [[2, 0], [2, 1]], {"0": a20, "1": w21}, 1, 2)
    d = plus.mock_diff(A)
    check("الفرق سالب", int(round(d["diff"])) == -50, d["diff"])
    text = plus.mock_diff_text(A)
    check("النص فيه 🔽", "🔽" in text, text[:300])
    check("النص فيه نصيحة drill", "/drill" in text, text)

    # ---------- الأوامر
    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    for cmd in ("qotdboard", "mockdiff"):
        check("الأمر /%s متسجل" % cmd, any(c and cmd in c for c in handlers), handlers)
    hl = plus.help_lines()
    for cmd in ("/qotdboard", "/mockdiff"):
        check("الدليل فيه %s" % cmd, cmd in hl, hl[:200])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات لوحة سؤال اليوم وفرق المحاكاة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
