#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: رسالة لأهلك /parentnote + أرشيف سؤال اليوم /qotdarchive (كوريو).

    python tests/parentnote_qotdarchive_test.py
"""
import asyncio
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-pq-")
os.environ["DB_PATH"] = str(Path(TMP) / "pq.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import content as C  # noqa: E402
import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 150101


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
    db.register_user(A, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    db.touch_student(A, "يوسف", "يوسف")

    # ---------- رسالة لأهلك
    text = plus.parent_note_text(A)
    check("النص فيه العنوان", "رسالة لأهلك" in text, text[:200])
    check("النص فيه كود للنسخ", "<code>" in text, text)
    check("النص فيه الاسم", "يوسف" in text, text)
    check("النص فيه mystats", "/mystats" in text, text)

    # بعد نشاط
    db.mark_lesson(A, 1, 1)
    db.mark_lesson(A, 1, 2)
    plus.award(A, 30, "lesson", "t1")
    db.record_answer(A, 1, 0, True, "q")
    text = plus.parent_note_text(A)
    check("النص فيه دروس", "درس" in text, text[:400])
    check("النص فيه نقط", "نقطة" in text, text)

    # ---------- أرشيف سؤال اليوم
    rows = plus.qotd_archive(A, 5)
    check("٥ أسئلة", len(rows) == 5, rows)
    check("كلها ليها إجابة", all(r["answer_text"] for r in rows), rows[:2])
    check("ولا واحد متجاوب", all(r["mine"] is None for r in rows), rows)

    t = plus.today()
    lv, qi, q = plus.qotd_pick(t.isoformat())
    right = int(q.get("answer", 0) or 0)
    wrong = (right + 1) % max(1, len(q.get("options") or []))
    add_qotd(A, t.isoformat(), right, True)
    add_qotd(A, (t - dt.timedelta(days=1)).isoformat(), wrong, False)

    rows = plus.qotd_archive(A, 5)
    check("النهارده صح", rows[0]["ok"] is True, rows[0])
    check("امبارح غلط", rows[1]["ok"] is False, rows[1])

    text = plus.qotd_archive_text(A, 5)
    check("النص فيه العدد", "جاوبت" in text, text[:300])
    check("النص فيه ✅", "✅" in text, text)
    check("النص فيه ❌", "❌" in text, text)
    check("النص فيه الصح", "الصح:" in text, text)
    check("النص فيه qotdreview", "/qotdreview" in text, text)

    # ---------- الأوامر
    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    for cmd in ("parentnote", "qotdarchive"):
        check("الأمر /%s متسجل" % cmd, any(c and cmd in c for c in handlers), handlers)
    hl = plus.help_lines()
    for cmd in ("/parentnote", "/qotdarchive"):
        check("الدليل فيه %s" % cmd, cmd in hl, hl[:200])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات رسالة الأهل وأرشيف سؤال اليوم ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
