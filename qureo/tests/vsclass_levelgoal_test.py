#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار «أنت مقابل الفصل» /vsclass وأهداف الدقة /levelgoal (كوريو).

    python tests/vsclass_levelgoal_test.py
"""
import asyncio
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-vc-")
os.environ["DB_PATH"] = str(Path(TMP) / "vc.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import content as C  # noqa: E402
import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B, Cc = 10061, 10062, 10063


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


async def run():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "أحمد"), (B, "منى"), (Cc, "سامي")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "01000000000")
        db.touch_student(uid, name, name)

    # ---------- مفيش بيانات
    avg = plus.class_averages()
    check("٣ طلاب", avg["students"] == 3, avg)
    check("مفيش دقة", avg["acc"] is None, avg)
    text = plus.vsclass_text(A)
    check("النص فيه أنت مقابل", "أنت مقابل الفصل" in text, text[:120])

    # ---------- بيانات: أحمد ٤ صح من ٤، منى ٢ من ٤، سامي ٠ من ٢
    for i in range(4):
        db.record_answer(A, 1, i, True, "س")
    db.record_answer(B, 1, 0, True, "س")
    db.record_answer(B, 1, 1, True, "س")
    db.record_answer(B, 1, 2, False, "س")
    db.record_answer(B, 1, 3, False, "س")
    db.record_answer(Cc, 1, 0, False, "س")
    db.record_answer(Cc, 1, 1, False, "س")

    avg = plus.class_averages()
    check("متوسط الدقة ٦٠", int(round(avg["acc"])) == 60, avg["acc"])
    check("متوسط الأسئلة ٣", int(round(avg["answers"])) == 3, avg["answers"])

    text_a = plus.vsclass_text(A)
    check("النص فيه دقة أحمد", "100%" in text_a, text_a[:400])
    check("النص فيه متوسط الفصل", "60%" in text_a, text_a)
    check("النص فيه إشارة أخضر", "🟢" in text_a, text_a)
    check("النص فيه الفصل كله", "الفصل كله" in text_a, text_a)

    text_c = plus.vsclass_text(Cc)
    check("سامي متأخر", "🔴" in text_c or "أقل من" in text_c, text_c[:400])

    # ---------- تركيز
    with db.connection() as c:
        c.execute("INSERT INTO px_focus(user_id,minutes,started,ends,state) VALUES(?,60,?,?, 'done')",
                  (A, plus.today().isoformat() + "T10:00:00", plus.today().isoformat() + "T11:00:00"))
    text_a = plus.vsclass_text(A)
    check("النص فيه تركيز", "تركيزك" in text_a, text_a)
    check("النص فيه ٦٠ دقيقة", "60" in text_a, text_a)

    # ---------- أهداف الدقة
    check("مفيش هدف", plus.acc_goal(A, 1) == 0, plus.acc_goal(A, 1))
    text = plus.acc_goal_text(A)
    check("النص فيه الدقة الحالية", "دقتك" in text, text[:300])
    check("النص فيه مفيش هدف", "مفيش هدف" in text, text)

    ok, msg = plus.set_acc_goal(A, 1, 80)
    check("الهدف اتحدد", ok and plus.acc_goal(A, 1) == 80, msg)
    ok2, _m = plus.set_acc_goal(A, 1, 10)
    check("هدف صغير مرفوض", not ok2, ok2)
    ok3, _m = plus.set_acc_goal(A, 99, 80)
    check("مستوى غلط مرفوض", not ok3, ok3)
    ok4, _m = plus.set_acc_goal(A, 1, "x")
    check("هدف مش رقم مرفوض", not ok4, ok4)

    text = plus.acc_goal_text(A)
    check("النص فيه الهدف", "80%" in text, text)
    check("النص فيه تحقق", "✅" in text, text)   # دقة ١٠٠ > ٨٠

    # ---------- هدف أعلى من الدقة
    plus.set_acc_goal(B, 1, 90)
    text_b = plus.acc_goal_text(B)
    check("منى فاضل", "فاضل" in text_b, text_b)
    check("منى فيه ٤٠", "40" in text_b, text_b)

    # ---------- الأمر
    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    check("الأمر /vsclass متسجل", any(c and "vsclass" in c for c in handlers), handlers)
    check("الأمر /levelgoal متسجل", any(c and "levelgoal" in c for c in handlers), handlers)

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات مقابل الفصل وأهداف الدقة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
