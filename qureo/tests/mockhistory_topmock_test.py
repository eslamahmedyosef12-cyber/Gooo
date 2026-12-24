#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار سجل المحاكاة /mockhistory وأحسن النتايج /topmock (كوريو).

    python tests/mockhistory_topmock_test.py
"""
import asyncio
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-mh-")
os.environ["DB_PATH"] = str(Path(TMP) / "mh.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B, Cc = 10071, 10072, 10073


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def mock(uid, score, total, state="done", day=None):
    day = day or plus.today().isoformat()
    with db.connection() as c:
        c.execute("INSERT INTO px_mock(user_id,picked,started,deadline,state,score,total) "
                  "VALUES(?,'[]',?,?,?,?,?)",
                  (uid, day + "T10:00:00", day + "T10:20:00", state, score, total))


async def run():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "أحمد"), (B, "منى"), (Cc, "سامي")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "01000000000")
        db.touch_student(uid, name, name)

    # ---------- مفيش محاكاة
    check("مفيش سجل", plus.mock_history(A) == [], plus.mock_history(A))
    text = plus.mock_history_text(A)
    check("النص بيشرح", "لسه ما خلصتش" in text, text[:150])

    rows, total = plus.top_mocks()
    check("مفيش نتايج للفصل", rows == [] and total == 0, (rows, total))
    text = plus.top_mocks_text()
    check("النص بيشجع", "لسه مفيش حد" in text, text[:150])

    # ---------- أحمد ٣ محاولات متحسنة
    mock(A, 4, 10, day=(plus.today() - __import__("datetime").timedelta(days=3)).isoformat())
    mock(A, 6, 10, day=(plus.today() - __import__("datetime").timedelta(days=2)).isoformat())
    mock(A, 9, 10, day=plus.today().isoformat())
    mock(A, 5, 10, state="live")   # مش محسوبة

    rows = plus.mock_history(A)
    check("٣ محاولات", len(rows) == 3, rows)
    text = plus.mock_history_text(A)
    check("النص فيه ٩٠", "90%" in text, text)
    check("النص فيه المتوسط", "المتوسط" in text, text)
    check("النص فيه أحسن نتيجة", "أحسن نتيجة" in text, text)
    check("النص بيقول بيتحسن", "بتتحسن" in text, text)
    check("النص فيه سهم", "⬆️" in text or "=" in text, text)

    # ---------- منى ٥٠٪، سامي ٨٠٪
    mock(B, 5, 10)
    mock(Cc, 8, 10)

    rows, total = plus.top_mocks()
    check("٣ في اللوحة", len(rows) == 3 and total == 3, (rows, total))
    check("أحمد الأول", int(rows[0]["user_id"]) == A, rows[0])
    check("سامي التاني", int(rows[1]["user_id"]) == Cc, rows[1])
    check("أحمد محاولاته ٣", int(rows[0]["tries"]) == 3, rows[0])

    text = plus.top_mocks_text(A)
    check("النص فيه أنت", "أنت" in text, text[:300])
    check("النص فيه أحمد", "أحمد" in text, text)
    check("النص فيه عدد الطلاب", "3" in text, text)
    check("النص فيه أحسن نتيجة ليك", "أحسن نتيجة ليك" in text, text)

    # ---------- الأمر
    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    check("الأمر /mockhistory متسجل", any(c and "mockhistory" in c for c in handlers), handlers)
    check("الأمر /topmock متسجل", any(c and "topmock" in c for c in handlers), handlers)

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات سجل المحاكاة ولوحة النتايج ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
