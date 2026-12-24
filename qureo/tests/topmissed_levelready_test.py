#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: أصعب أسئلة الفصل /topmissed + جاهزية المستوى /levelready (كوريو).

    python tests/topmissed_levelready_test.py
"""
import asyncio
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-tl-")
os.environ["DB_PATH"] = str(Path(TMP) / "tl.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import content as C  # noqa: E402
import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B, D = 60101, 60102, 60103


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def add_mistake(uid, lv, qi, hits=1):
    with db.connection() as c:
        c.execute("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
                  "VALUES(?,?,?,?,0,?)",
                  (uid, lv, qi, hits, plus.now().isoformat(timespec="seconds")))


async def run():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "أحمد"), (B, "منى"), (D, "سيد")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "01000000000")
        db.touch_student(uid, name, name)

    # ---------- أصعب أسئلة الفصل
    check("مفيش أسئلة صعبة", plus.top_missed_questions() == [], plus.top_missed_questions())
    text = plus.top_missed_text()
    check("النص بيقول تمام", "مفيش أخطاء مفتوحة" in text, text[:200])

    add_mistake(A, 2, 0, hits=2)
    add_mistake(B, 2, 0, hits=1)
    add_mistake(D, 2, 0, hits=1)
    add_mistake(A, 3, 1, hits=5)

    rows = plus.top_missed_questions()
    check("سؤالين", len(rows) == 2, rows)
    check("الأول هو ٢/٠", rows[0]["level"] == 2 and rows[0]["qidx"] == 0, rows[0])
    check("٣ طلاب", rows[0]["students"] == 3, rows[0])
    check("٤ غلطات", rows[0]["hits"] == 4, rows[0])
    check("فيه نص السؤال", bool(rows[0]["q"]), rows[0])

    text = plus.top_missed_text()
    check("النص فيه العدد", "3 طالب" in text, text[:400])
    check("النص فيه مستوى", "مستوى" in text, text)

    # ---------- جاهزية المستوى
    lvl = 2
    lessons = C.level(lvl)["lessons"]
    quiz = C.level(lvl)["quiz"]

    r = plus.level_ready(B, lvl)
    check("جاهزية موجودة", r is not None and r["level"] == lvl, r)
    check("مفيش دروس", r["seen"] == 0 and r["lessons"] == len(lessons), r)
    check("فيه أخطاء", r["misses"] >= 1, r)
    check("درجة واطية", r["score"] < 50, r)

    text = plus.level_ready_text(B, lvl)
    check("النص فيه العنوان", "مستوى 2" in text, text[:200])
    check("النص فيه الدروس", "دروس" in text, text)
    check("النص فيه الخطوات", "•" in text, text)

    # بعد فتح كل الدروس والإجابة صح على كل الأسئلة
    for i in range(1, len(lessons) + 1):
        db.mark_lesson(B, lvl, i)
    for qi, q in enumerate(quiz):
        if q.get("t") == "mcq" and q.get("options"):
            db.record_answer(B, lvl, qi, True, "q")
    with db.connection() as c:
        c.execute("UPDATE mistakes SET mastered=1 WHERE user_id=? AND level=?", (B, lvl))
    r2 = plus.level_ready(B, lvl)
    check("الدروس اتفتحت", r2["seen"] == r2["lessons"], r2)
    check("الدقة عالية", r2["acc"] is not None and r2["acc"] >= 0.85, r2)
    check("مفيش أخطاء", r2["misses"] == 0, r2)
    check("الدرجة عالية", r2["score"] >= 85, r2)
    text = plus.level_ready_text(B, lvl)
    check("النص بيقول جاهز", "جاهز — خد الشهادة" in text, text[:400])

    # ملخص كل المستويات
    text_all = plus.level_ready_text(B)
    check("ملخص المستويات", "جاهزيتك للمستويات" in text_all, text_all[:200])
    check("فيه نسبة", "%" in text_all, text_all)

    # مستوى غلط
    text_bad = plus.level_ready_text(B, "999")
    check("مستوى مش موجود", "مش موجود" in text_bad, text_bad)

    # ---------- الأوامر
    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    for cmd in ("topmissed", "levelready"):
        check("الأمر /%s متسجل" % cmd, any(c and cmd in c for c in handlers), handlers)
    hl = plus.help_lines()
    for cmd in ("/topmissed", "/levelready"):
        check("الدليل فيه %s" % cmd, cmd in hl, hl[:200])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات أصعب أسئلة الفصل وجاهزية المستوى ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
