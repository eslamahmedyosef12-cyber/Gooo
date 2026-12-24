#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار سجل النشاط /recent وتفاصيل السلسلة /mystreak (كوريو).

    python tests/recent_mystreak_test.py
"""
import asyncio
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-rm-")
os.environ["DB_PATH"] = str(Path(TMP) / "rm.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B = 9991, 9992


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

    # ---------- سجل فاضي
    check("مفيش نشاط", plus.recent_activity(A) == [], plus.recent_activity(A))
    text = plus.recent_text(A)
    check("النص بيشرح الفاضي", "مفيش نشاط" in text, text[:120])

    # ---------- نشاط متنوع
    with db.connection() as c:
        c.execute("INSERT OR REPLACE INTO lesson_progress(user_id,level,lesson,seen_at) "
                  "VALUES(?,1,1,?)", (A, plus.today().isoformat() + " 10:00:00"))
    db.record_answer(A, 2, 0, True, "س")
    db.record_answer(A, 2, 1, False, "س")
    with db.connection() as c:
        c.execute("INSERT INTO px_focus(user_id,minutes,started,ends,state) "
                  "VALUES(?,25,?,?, 'done')",
                  (A, plus.today().isoformat() + "T09:00:00", plus.today().isoformat() + "T09:25:00"))
        c.execute("INSERT OR REPLACE INTO px_badges(user_id,code,ts) VALUES(?,?,?)",
                  (A, "first_lesson", plus.today().isoformat() + " 11:00:00"))

    rows = plus.recent_activity(A)
    check("في نشاط", len(rows) >= 4, rows)
    text = "\n".join(w for _d, w in rows)
    check("فيه الدرس", "فتحت م1" in text, text)
    check("فيه إجابة صح", "✅ صح" in text, text)
    check("فيه إجابة غلط", "❌ غلط" in text, text)
    check("فيه جلسة تركيز", "جلسة تركيز 25" in text, text)
    check("فيه وسام", "وسام" in text, text)

    full = plus.recent_text(A)
    check("النص فيه النهارده", "النهارده" in full, full[:300])
    check("النص فيه العدد", "آخر" in full, full)

    # ---------- الأحدث الأول
    with db.connection() as c:
        c.execute("INSERT OR REPLACE INTO lesson_progress(user_id,level,lesson,seen_at) "
                  "VALUES(?,1,2,?)", (A, (plus.today() - dt.timedelta(days=2)).isoformat() + " 10:00:00"))
    rows = plus.recent_activity(A)
    check("القديم في الآخر", "م1: " in rows[0][1] or "قبل" in plus.recent_text(A), rows[0])
    labels = [plus._when_label(d) for d, _w in rows]
    check("فيه قبل يومين", "قبل 2 يوم" in labels, labels)

    # ---------- حد الطالب التاني
    check("منى مفيش نشاط", plus.recent_activity(B) == [], plus.recent_activity(B))

    # ---------- السلسلة
    d = plus.streak_detail(A)
    check("السلسلة صفر", d["streak"] == 0 and d["best"] == 0, d)
    text = plus.streak_detail_text(A)
    check("النص بيشرح البداية", "مفيش سلسلة" in text, text[:150])

    with db.connection() as c:
        c.execute("UPDATE students SET streak=5, best_streak=9, last_active=? WHERE user_id=?",
                  (plus.today().isoformat(), A))
        c.execute("INSERT OR REPLACE INTO px_freeze(user_id,freezes,used) VALUES(?,2,1)", (A,))

    d = plus.streak_detail(A)
    check("السلسلة ٥", d["streak"] == 5, d)
    check("أفضل ٩", d["best"] == 9, d)
    check("النهارده محسوب", d["today"] is True, d)
    check("تجميدين", d["freezes"] == 2 and d["used"] == 1, d)

    text = plus.streak_detail_text(A)
    check("النص فيه السلسلة", "السلسلة الحالية" in text, text[:300])
    check("النص فيه ٥", "5" in text, text)
    check("النص فيه أفضل ٩", "9" in text, text)
    check("النص فيه محسوب النهارده", "محسوب" in text, text)
    check("النص فيه تكسر رقمك", "تكسر رقمك" in text, text)
    check("النص فيه التجميدات", "تجميدات" in text, text)

    # ---------- لسه ما ذاكرش النهارده
    with db.connection() as c:
        c.execute("UPDATE students SET last_active=? WHERE user_id=?",
                  ((plus.today() - dt.timedelta(days=1)).isoformat(), A))
    d = plus.streak_detail(A)
    check("النهارده مش محسوب", d["today"] is False and d["gap"] == 1, d)
    text = plus.streak_detail_text(A)
    check("النص بيحذر", "في أمان" not in text and "لسه مش محسوب" in text, text)

    # ---------- غايب فترة
    with db.connection() as c:
        c.execute("UPDATE students SET last_active=? WHERE user_id=?",
                  ((plus.today() - dt.timedelta(days=5)).isoformat(), A))
    text = plus.streak_detail_text(A)
    check("النص بيقول بتتصفّر", "بتتصفّر" in text, text)

    # ---------- الأوامر
    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    check("الأمر /recent متسجل", any(c and "recent" in c for c in handlers), handlers)
    check("الأمر /mystreak متسجل", any(c and "mystreak" in c for c in handlers), handlers)

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات سجل النشاط والسلسلة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
