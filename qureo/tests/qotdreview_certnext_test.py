#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: مراجعة سؤال إمبارح /qotdreview + أقرب شهادة /certnext (كوريو).

    python tests/qotdreview_certnext_test.py
"""
import asyncio
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-qc-")
os.environ["DB_PATH"] = str(Path(TMP) / "qc.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import content as C  # noqa: E402
import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B = 100101, 100102


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def add_qotd(uid, day, opt, correct):
    with db.connection() as c:
        c.execute("INSERT OR REPLACE INTO px_qotd(user_id,day,level,qidx,opt,correct) "
                  "VALUES(?,?,?,?,?,?)", (uid, day, 2, 0, opt, int(bool(correct))))


async def run():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "أحمد"), (B, "منى")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "01000000000")
        db.touch_student(uid, name, name)

    yday = plus.today() - dt.timedelta(days=1)
    lv, qi, q = plus.qotd_pick(yday.isoformat())
    check("سؤال إمبارح موجود", q is not None, (lv, qi))
    right = int(q.get("answer", 0) or 0)
    wrong = (right + 1) % max(1, len(q.get("options") or []))

    # ---------- مراجعة سؤال إمبارح
    d = plus.qotd_review(A)
    check("فيه مراجعة", d is not None, d)
    check("إجابته صح", d["answer"] == right, d)
    check("ما جاوبش", d["mine"] is None and d["correct_flag"] is None, d)
    check("فيه النص", bool(d["q"]), d)

    text = plus.qotd_review_text(A)
    check("النص فيه الصح", "الإجابة الصح" in text, text[:400])
    check("النص فيه ما جاوبتش", "ما جاوبتش" in text, text)

    add_qotd(A, yday.isoformat(), wrong, False)
    d = plus.qotd_review(A)
    check("إجابته غلط", d["mine"] == wrong and d["correct_flag"] is False, d)
    text = plus.qotd_review_text(A)
    check("النص فيه إجابتك", "إجابتك كانت" in text, text[:500])
    check("النص فيه ليه", "ليه" in text or not d["why"], text)

    add_qotd(B, yday.isoformat(), right, True)
    d = plus.qotd_review(B)
    check("منى صح", d["correct_flag"] is True, d)
    text = plus.qotd_review_text(B)
    check("النص بيقول صح", "إجابتك كانت صح" in text, text)

    # ---------- أقرب شهادة
    rows = plus.cert_next(B)
    check("فيه صفوف", len(rows) >= 1, rows)
    check("أعلى جاهزية الأول", rows[0]["score"] >= rows[-1]["score"], rows)
    check("فيه فاضل دروس", "left_lessons" in rows[0], rows[0])

    text = plus.cert_next_text(B)
    check("النص فيه العنوان", "أقرب شهادة" in text, text[:300])
    check("النص فيه مستوى", "مستوى" in text, text)
    check("النص فيه نسبة", "%" in text, text)

    # مستوى جاهز
    lvl = rows[0]["level"]
    lessons = C.level(lvl)["lessons"]
    for i in range(1, len(lessons) + 1):
        db.mark_lesson(B, lvl, i)
    for qi2, qq in enumerate(C.level(lvl)["quiz"]):
        if qq.get("t") == "mcq" and qq.get("options"):
            db.record_answer(B, lvl, qi2, True, "q")
    rows = plus.cert_next(B)
    check("بقى الأول", rows[0]["level"] == lvl and rows[0]["score"] >= 85, rows[0])
    text = plus.cert_next_text(B)
    check("النص بيقول خد الشهادة", "خد شهادتك" in text, text[:400])

    # ---------- الأوامر
    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    for cmd in ("qotdreview", "certnext"):
        check("الأمر /%s متسجل" % cmd, any(c and cmd in c for c in handlers), handlers)
    hl = plus.help_lines()
    for cmd in ("/qotdreview", "/certnext"):
        check("الدليل فيه %s" % cmd, cmd in hl, hl[:200])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات مراجعة سؤال إمبارح وأقرب شهادة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
