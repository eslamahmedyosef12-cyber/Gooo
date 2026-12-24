#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار الأسئلة المحفوظة /saved وأفضل أرقامك /best (كوريو).

    python tests/saved_best_test.py
"""
import asyncio
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-bm-")
os.environ["DB_PATH"] = str(Path(TMP) / "bm.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import content as C  # noqa: E402
import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B = 10021, 10022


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

    # ---------- محفوظات فاضية
    check("مفيش محفوظات", plus.bm_list(A) == [], plus.bm_list(A))
    text = plus.saved_text(A)
    check("النص بيشرح", "مفيش أسئلة محفوظة" in text, text[:150])

    # ---------- حفظ سؤال
    check("حفظ سؤال موجود", plus.bm_add(A, 2, 0) is True)
    check("سؤال مش موجود مرفوض", plus.bm_add(A, 99, 0) is False)
    check("محفوظ", plus.bm_saved(A, 2, 0) is True)
    check("مش محفوظ لغيره", plus.bm_saved(B, 2, 0) is False)
    check("الحفظ مكرر مش بيكرر", plus.bm_add(A, 2, 0) is True and len(plus.bm_list(A)) == 1,
          plus.bm_list(A))

    rows = plus.bm_list(A)
    check("فيه سؤال واحد", len(rows) == 1, rows)
    check("نص السؤال من المحتوى", rows[0]["text"] == C.level(2)["quiz"][0]["q"],
          rows[0]["text"][:40])
    check("معاه الإجابة", 0 <= rows[0]["answer"] < len(rows[0]["options"]), rows[0]["answer"])

    text = plus.saved_text(A)
    check("النص فيه السؤال", "م2 س1" in text, text[:300])
    check("النص فيه الإجابة", "✅" in text, text)
    check("النص فيه العدد", "1" in text, text)

    kb = plus.saved_kb(A)
    datas = [b.callback_data for row in kb.inline_keyboard for b in row]
    check("زرار المسح", "px:bmx:2:0" in datas, datas)

    # ---------- المسح
    plus.bm_del(A, 2, 0)
    check("اتمسح", plus.bm_saved(A, 2, 0) is False)
    check("القائمة فاضية", plus.bm_list(A) == [])

    # ---------- أفضل الأرقام
    b = plus.my_best(A)
    check("مفيش أرقام", b["focus_max"] == 0 and b["answered"] == 0 and b["lessons"] == 0, b)
    text = plus.my_best_text(A)
    check("النص بيشرح الفاضي", "لسه مفيش أرقام" in text, text[:150])

    with db.connection() as c:
        c.execute("INSERT INTO px_focus(user_id,minutes,started,ends,state) VALUES(?,45,?,?, 'done')",
                  (A, plus.today().isoformat() + "T10:00:00", plus.today().isoformat() + "T10:45:00"))
        c.execute("INSERT INTO px_focus(user_id,minutes,started,ends,state) VALUES(?,20,?,?, 'done')",
                  (A, plus.today().isoformat() + "T12:00:00", plus.today().isoformat() + "T12:20:00"))
        c.execute("INSERT OR REPLACE INTO px_league(user_id,week,points) VALUES(?,?,?)",
                  (A, plus.week_key(), 120))
        c.execute("INSERT OR REPLACE INTO lesson_progress(user_id,level,lesson) VALUES(?,1,1)", (A,))
    db.record_answer(A, 2, 0, True, "س")
    db.record_answer(A, 2, 1, False, "س")
    with db.connection() as c:
        c.execute("UPDATE students SET streak=4, best_streak=8 WHERE user_id=?", (A,))

    b = plus.my_best(A)
    check("أطول جلسة ٤٥", b["focus_max"] == 45, b)
    check("أكثر يوم تركيز ٦٥", b["focus_day_m"] == 65, b)
    check("أعلى نقاط ١٢٠", b["pts"] == 120, b)
    check("دروس ١", b["lessons"] == 1, b)
    check("إجابات ٢ وصح ١", b["answered"] == 2 and b["correct"] == 1, b)
    check("سلسلة ٤ وأفضل ٨", b["streak"] == 4 and b["best"] == 8, b)

    text = plus.my_best_text(A)
    check("النص فيه أطول جلسة", "أطول جلسة" in text and "45" in text, text)
    check("النص فيه أكثر يوم تركيز", "أكثر يوم تركيز" in text and "65" in text, text)
    check("النص فيه النقاط", "أعلى نقاط" in text and "120" in text, text)
    check("النص فيه الدروس", "دروس فتحتها" in text, text)
    check("النص فيه الدقة", "50%" in text, text)
    check("النص فيه السلسلة", "أفضل سلسلة" in text and "8" in text, text)

    # ---------- الأوامر
    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    check("الأمر /save متسجل", any(c and "save" in c for c in handlers), handlers)
    check("الأمر /saved متسجل", any(c and "saved" in c for c in handlers), handlers)
    check("الأمر /best متسجل", any(c and "best" in c for c in handlers), handlers)

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات المحفوظات وأفضل الأرقام ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
