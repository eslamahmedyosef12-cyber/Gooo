#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار أسئلة الفصل الصعبة /hardqs ولوحة التركيز /topfocus (كوريو).

    python tests/hardqs_topfocus_test.py
"""
import asyncio
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-hq-")
os.environ["DB_PATH"] = str(Path(TMP) / "hq.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import content as C  # noqa: E402
import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B, Cc, D = 9951, 9952, 9953, 9954
OWNER = 777


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def add_focus(uid, minutes, day):
    with db.connection() as c:
        c.execute("INSERT INTO px_focus(user_id,minutes,started,ends,state) "
                  "VALUES(?,?,?,?, 'done')",
                  (uid, int(minutes), day + "T10:00:00", day + "T10:25:00"))


async def run():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "أحمد"), (B, "منى"), (Cc, "سامي"), (D, "هدى")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "01000000000")
        db.touch_student(uid, name, name)

    # ---------- مفيش بيانات
    check("مفيش أسئلة صعبة", plus.hard_questions() == [], plus.hard_questions())
    text = plus.hard_questions_text()
    check("النص بيشرح الفاضي", "مفيش بيانات" in text, text[:120])

    # ---------- أسئلة: سؤال صعب على ٣، سؤال متوسط، سؤال سهل
    # qidx في الداتابيز 0-based
    for uid in (A, B, Cc):
        db.record_answer(uid, 2, 0, False, "س")
    db.record_answer(D, 2, 0, True, "س")
    db.record_answer(A, 2, 1, False, "س")
    db.record_answer(B, 2, 1, True, "س")
    db.record_answer(A, 2, 2, True, "س")
    db.record_answer(B, 2, 2, True, "س")

    rows = plus.hard_questions(min_students=2)
    check("في أسئلة صعبة", len(rows) >= 1, rows)
    check("الأصعب الأول (م٢ س١)", rows[0]["level"] == 2 and rows[0]["qidx"] == 0, rows[0])
    check("نسبة الغلط ٧٥٪", int(round(rows[0]["pct"])) == 75, rows[0])
    check("٣ غلطوا من ٤", rows[0]["wrong"] == 3 and rows[0]["n"] == 4, rows[0])
    check("السؤال السهل مش موجود", all(r["qidx"] != 2 for r in rows), rows)
    check("نص السؤال جاي من المحتوى", rows[0]["text"] == C.level(2)["quiz"][0]["q"], rows[0]["text"][:40])

    text = plus.hard_questions_text()
    check("النص فيه اسم السؤال", "م2 س1" in text, text[:300])
    check("النص فيه النسبة", "75%" in text, text)
    check("النص فيه عدد الطلاب", "3" in text and "4" in text, text)
    check("النص بيوجه لأمر q", "/q" in text, text)

    # ---------- حد أدنى للطلاب
    rows3 = plus.hard_questions(min_students=3)
    check("بحد ٣ طلاب", all(r["n"] >= 3 for r in rows3), rows3)

    # ---------- لوحة التركيز
    today = plus.today()
    rows, total = plus.focus_board()
    check("مفيش تركيز لسه", rows == [] and total == 0, (rows, total))
    text = plus.focus_board_text()
    check("النص بيشرح الفاضي", "مفيش جلسات" in text, text[:120])

    add_focus(A, 50, today.isoformat())
    add_focus(A, 25, (today - dt.timedelta(days=2)).isoformat())
    add_focus(B, 40, today.isoformat())
    add_focus(Cc, 10, (today - dt.timedelta(days=9)).isoformat())  # خارج الأسبوع

    rows, total = plus.focus_board()
    check("تلاتة في اللوحة (بدون القديم)", len(rows) == 2 and total == 2, (rows, total))
    check("أحمد الأول ٧٥ دقيقة", rows[0]["user_id"] == A and int(rows[0]["m"]) == 75, rows[0])
    check("منى ٤٠", rows[1]["user_id"] == B and int(rows[1]["m"]) == 40, rows[1])
    check("سامي مش في اللوحة", all(r["user_id"] != Cc for r in rows), rows)

    text = plus.focus_board_text(A)
    check("النص فيه أحمد", "أحمد" in text, text[:300])
    check("النص فيه ٧٥", "75" in text, text)
    check("النص فيه نصيبتك", "انت:" in text, text[-200:])
    check("النص فيه عدد الطلاب", "2" in text, text)

    # ---------- الأوامر
    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    check("الأمر /topfocus متسجل", any(c and "topfocus" in c for c in handlers), handlers)
    check("الأمر /hardqs متسجل", any(c and "hardqs" in c for c in handlers), handlers)

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات أسئلة الفصل ولوحة التركيز ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
