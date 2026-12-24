#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار ترتيب الدقة والتحسن (كوريو).

    python tests/accuracy_board_test.py
"""
import asyncio
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-acc-")
os.environ["DB_PATH"] = str(Path(TMP) / "acc.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B, C = 9701, 9702, 9703


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def add_attempts(uid, correct, wrong, level=2):
    for _ in range(correct):
        db.record_answer(uid, level, 0, True, "س")
    for _ in range(wrong):
        db.record_answer(uid, level, 0, False, "س")


async def run():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "أحمد"), (B, "منى"), (C, "سامي")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "01000000000")
        db.touch_student(uid, name, name)

    # ---------- مفيش بيانات
    top, improved = plus.accuracy_board()
    check("مفيش ترتيب من غير إجابات", top == [] and improved == [], (top, improved))
    text = plus.accuracy_board_text()
    check("النص بيشرح", "مفيش حد جاوب" in text, text[:120])

    # ---------- أحمد ٩٠٪، منى ٦٠٪، سامي ٣ أسئلة بس
    add_attempts(A, 9, 1)
    add_attempts(B, 6, 4)
    add_attempts(C, 3, 0)

    top, improved = plus.accuracy_board()
    check("اثنين في الترتيب", len(top) == 2, top)
    check("الأول أحمد ٩٠٪", top[0]["uid"] == A and int(round(top[0]["acc"])) == 90, top[0])
    check("التاني منى ٦٠٪", top[1]["uid"] == B and int(round(top[1]["acc"])) == 60, top[1])
    check("سامي مش في الترتيب (أقل من ١٠)", all(r["uid"] != C for r in top), top)

    text = plus.accuracy_board_text(A)
    check("النص فيه أحمد", "أحمد" in text, text[:300])
    check("النص فيه دقتك", "دقتك" in text, text[-200:])

    # ---------- حد مأخدش ١٠: بيقول محتاج كام
    text = plus.accuracy_board_text(C)
    check("سامي بيقول محتاج أسئلة", "محتاج" in text, text[-200:])

    # ---------- دقة شخصية
    text = plus.my_accuracy_text(A)
    check("الدقة الشخصية", "90%" in text, text[:300])
    check("فيها أقوى مستوى", "أقوى مستوى" in text or "مفيش إجابات" in text, text[:400])

    # ---------- التحسن: نحتاج أسبوع فات، فنسجّل محاولات قديمة يدويًا
    with db.connection() as c:
        c.execute("DELETE FROM attempts WHERE user_id=?", (B,))
        for _ in range(4):
            c.execute("INSERT INTO attempts(user_id, level, question, correct, created) "
                      "VALUES(?,?,?,?, datetime('now','-9 days'))", (B, 2, "س", 1))
        for _ in range(6):
            c.execute("INSERT INTO attempts(user_id, level, question, correct, created) "
                      "VALUES(?,?,?,?, datetime('now','-9 days'))", (B, 2, "س", 0))
    add_attempts(B, 8, 2)
    top, improved = plus.accuracy_board()
    check("منى بقت في الترتيب", any(r["uid"] == B for r in top), top)
    check("فيها تحسن", any(r["uid"] == B and r["diff"] and r["diff"] > 0 for r in top), top)
    text = plus.accuracy_board_text()
    check("النص فيه أكتر واحد اتحسن", "اتحسن" in text, text[:400])

    # ---------- الأوامر
    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    check("الأوامر متسجلة", any(c and "topacc" in c for c in handlers)
          and any(c and "myacc" in c for c in handlers))

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات ترتيب الدقة والتحسن ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
