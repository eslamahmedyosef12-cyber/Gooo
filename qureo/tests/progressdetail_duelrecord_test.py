#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار تفصيل التقدم /progressdetail وسجل المبارزات /duelrecord (كوريو).

    python tests/progressdetail_duelrecord_test.py
"""
import asyncio
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-pd-")
os.environ["DB_PATH"] = str(Path(TMP) / "pd.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import content as C  # noqa: E402
import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B = 10051, 10052


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def duel(code, host, guest, hs, gs, state="done"):
    with db.connection() as c:
        c.execute("INSERT OR REPLACE INTO px_duel(code,host,guest,picked,state,host_score,guest_score) "
                  "VALUES(?,?,?,?,?,?,?)", (code, host, guest, "[]", state, hs, gs))


async def run():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "أحمد"), (B, "منى")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "01000000000")
        db.touch_student(uid, name, name)

    # ---------- مفيش تقدم
    rows = plus.level_breakdown(A)
    check("كل المستويات في التفصيل", len(rows) == C.levels_count(), len(rows))
    check("مفيش مستوى متفتح", all(r["lessons"] == 0 and r["answers"] == 0 for r in rows), rows[:2])
    text = plus.progress_detail_text(A)
    check("النص بيشرح", "لسه ما بدأتش" in text, text[:150])

    # ---------- نشاط في مستويين
    with db.connection() as c:
        for ls in (1, 2):
            c.execute("INSERT OR REPLACE INTO lesson_progress(user_id,level,lesson) VALUES(?,1,?)", (A, ls))
    for _ in range(3):
        db.record_answer(A, 1, 0, True, "س")
    db.record_answer(A, 2, 0, False, "س")

    rows = plus.level_breakdown(A)
    lv1 = [r for r in rows if r["level"] == 1][0]
    lv2 = [r for r in rows if r["level"] == 2][0]
    check("مستوى ١ فيه درسين", lv1["lessons"] == 2, lv1)
    check("مستوى ١ دقة ١٠٠", lv1["acc"] == 100, lv1)
    check("مستوى ٢ دقة ٠", lv2["acc"] == 0, lv2)
    check("مستوى ٢ فيه خطأ مفتوح", lv2["mistakes"] == 1, lv2)

    text = plus.progress_detail_text(A)
    check("النص فيه م١", "م1" in text, text[:300])
    check("النص فيه دقة", "دقة" in text, text)
    check("النص فيه أقوى مستوى", "أقوى مستوى" in text, text)
    check("النص فيه محتاج شغل", "محتاج شغل" in text, text)
    check("النص فيه أخطاء مفتوحة", "أخطاء مفتوحة" in text, text)
    check("النص فيه بار", "█" in text, text)
    check("مفيش أوامر وهمية", "/ls" not in text and "/quiz" not in text, text)

    # ---------- مبارزات
    d = plus.duel_record(A)
    check("مفيش مبارزات", d["games"] == 0, d)
    text = plus.duel_record_text(A)
    check("النص بيشرح", "لسه ما خلصتش" in text, text[:150])

    duel("D1", A, B, 5, 3)
    duel("D2", B, A, 6, 4)
    duel("D3", A, B, 2, 2)
    duel("D4", A, B, 0, 0, state="live")     # مش محسوبة
    d = plus.duel_record(A)
    check("٣ مبارزات", d["games"] == 3, d)
    check("فوز ١", d["wins"] == 1, d)
    check("خسارة ١", d["losses"] == 1, d)
    check("تعادل ١", d["draws"] == 1, d)
    check("أكبر فرق ٢", d["best"] == 2, d)

    text = plus.duel_record_text(A)
    check("النص فيه العدد", "3" in text, text[:300])
    check("النص فيه فوز", "فوز" in text, text)
    check("النص فيه نسبة", "%" in text, text)
    check("النص فيه أكبر فرق", "أكبر فرق" in text, text)

    d_b = plus.duel_record(B)
    check("منى نفس الأرقام", d_b["wins"] == 1 and d_b["losses"] == 1, d_b)

    # ---------- الأوامر
    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    check("الأمر /progressdetail متسجل",
          any(c and "progressdetail" in c for c in handlers), handlers)
    check("الأمر /duelrecord متسجل", any(c and "duelrecord" in c for c in handlers), handlers)

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات تفصيل التقدم وسجل المبارزات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
