#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: جاهزية الفصل /classready + نقاطي النهارده /myxp (كوريو).

    python tests/classready_myxp_test.py
"""
import asyncio
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-cm-")
os.environ["DB_PATH"] = str(Path(TMP) / "cm.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B = 190101, 190102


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

    # ---------- جاهزية الفصل
    rows = plus.class_ready()
    check("٢ طلاب", len(rows) == 2, rows)
    check("فيه درجة", all("score" in r for r in rows), rows[:1])
    text = plus.class_ready_text()
    check("النص فيه العنوان", "جاهزية الفصل" in text, text[:250])
    check("النص فيه المتوسط", "متوسط الفصل" in text, text)
    check("النص فيه أقل ٥", "أقل ٥ جاهزية" in text, text)

    # أحمد يشتغل → جاهزيته تعلى
    for qi in range(4):
        db.record_answer(A, 1, qi, True, "q")
    db.mark_lesson(A, 1, 1)
    plus.award(A, 20, "lesson", "t1")

    rows = plus.class_ready()
    by = {r["uid"]: r for r in rows}
    check("أحمد أعلى", by[A]["score"] >= by[B]["score"], by)
    check("الترتيب تصاعدي", rows[0]["score"] <= rows[-1]["score"], rows)

    text = plus.class_ready_text()
    check("النص فيه اسم", "منى" in text or "أحمد" in text, text[:400])

    # ---------- نقاطي النهارده
    d = plus.my_xp_today(B)
    check("منى صفر", d["xp"] == 0 and d["pos"] == 0, d)
    text = plus.my_xp_text(B)
    check("النص بيطلب daily", "/daily" in text, text[:250])

    plus.award(B, 30, "lesson", "b1")
    plus.award(B, 10, "qotd", "b2")
    plus.award(A, 15, "lesson", "a1")

    d = plus.my_xp_today(B)
    check("منى ٤٠", d["xp"] == 40, d)
    check("منى الأول", d["pos"] == 1, d)
    check("فيه ٢ في الترتيب", d["total"] == 2, d)

    text = plus.my_xp_text(B)
    check("النص فيه النقاط", "40" in text, text[:300])
    check("النص فيه الترتيب", "ترتيبك النهارده" in text, text)
    check("النص فيه الأول", "إنت الأول" in text, text)

    d2 = plus.my_xp_today(A)
    check("أحمد ٣٥", d2["xp"] == 35, d2)
    text2 = plus.my_xp_text(A)
    check("أحمد التاني", "2" in text2, text2[:300])

    # ---------- الأوامر
    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    for cmd in ("classready", "myxp"):
        check("الأمر /%s متسجل" % cmd, any(c and cmd in c for c in handlers), handlers)
    hl = plus.help_lines()
    for cmd in ("/classready", "/myxp"):
        check("الدليل فيه %s" % cmd, cmd in hl, hl[:200])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات جاهزية الفصل ونقاطي ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
