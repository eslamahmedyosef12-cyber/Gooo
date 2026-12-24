#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار صحة البطاقات /srsstats وطلاب غايبين /absent (كوريو).

    python tests/srsstats_absent_test.py
"""
import asyncio
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-sh-")
os.environ["DB_PATH"] = str(Path(TMP) / "sh.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B, Cc = 9981, 9982, 9983


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def card(uid, level, qidx, due, interval=1, lapses=0, reps=1):
    with db.connection() as c:
        c.execute("INSERT OR REPLACE INTO px_srs(user_id,level,qidx,ease,interval_days,"
                  "reps,lapses,due) VALUES(?,?,?,2.5,?,?,?,?)",
                  (uid, int(level), int(qidx), int(interval), int(reps), int(lapses), due))


async def run():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "أحمد"), (B, "منى"), (Cc, "سامي")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "01000000000")
        db.touch_student(uid, name, name)

    today = plus.today()
    iso = today.isoformat()

    # ---------- مفيش بطاقات
    h = plus.srs_health(A)
    check("مفيش بطاقات", h["total"] == 0 and h["due"] == 0, h)
    text = plus.srs_health_text(A)
    check("النص بيشرح الفاضي", "مفيش بطاقات" in text, text[:120])

    # ---------- بطاقات متنوعة
    card(A, 1, 0, iso, interval=1, reps=1)                                  # مستحقة النهارده
    card(A, 1, 1, (today - dt.timedelta(days=3)).isoformat(), interval=1, reps=1)  # متأخرة
    card(A, 2, 0, (today + dt.timedelta(days=30)).isoformat(), interval=30, reps=5)  # متقنة
    card(A, 2, 1, (today + dt.timedelta(days=2)).isoformat(), interval=2, reps=2, lapses=4)  # عالقة

    h = plus.srs_health(A)
    check("٤ بطاقات", h["total"] == 4, h)
    check("متقنة ١", h["mastered"] == 1, h)
    check("عالقة ١", h["leech"] == 1, h)
    check("متأخرة ١", h["late"] == 1, h)
    check("مستحقة ٢", h["due"] == 2, h)
    check("متوسط الفاصل موجب", h["avg_gap"] > 0, h["avg_gap"])

    text = plus.srs_health_text(A)
    check("النص فيه الإجمالي", "إجمالي البطاقات" in text, text[:400])
    check("النص فيه ٤", "4" in text, text)
    check("النص فيه متأخرة", "متأخرة" in text, text)
    check("النص فيه متقنة", "متقنة" in text, text)
    check("النص فيه عالقة", "عالقة" in text, text)
    check("النص فيه بار", "█" in text or "░" in text, text)

    # ---------- طالب تاني ميتأثرش
    check("منى مفيش بطاقات", plus.srs_health(B)["total"] == 0, plus.srs_health(B))

    # ---------- غايبين
    rows, total = plus.absent_students()
    check("مفيش غايبين (كلهم نشطين)", rows == [] and total == 0, (rows, total))
    text = plus.absent_text()
    check("النص بيقول مفيش", "مفيش حد غايب" in text, text[:120])

    with db.connection() as c:
        c.execute("UPDATE students SET last_active=? WHERE user_id=?",
                  ((today - dt.timedelta(days=10)).isoformat(), Cc))
        c.execute("UPDATE students SET last_active=? WHERE user_id=?",
                  ((today - dt.timedelta(days=3)).isoformat(), B))

    rows, total = plus.absent_students()
    check("سامي غايب بس (أكتر من ٧)", len(rows) == 1 and int(rows[0]["user_id"]) == Cc,
          (rows, total))
    check("العدد ١", total == 1, total)
    text = plus.absent_text()
    check("النص فيه سامي", "سامي" in text, text[:300])
    check("النص فيه عدد الأيام", "10" in text, text)
    check("النص فيه الإجمالي", "إجمالي الغايبين" in text, text)

    rows3, total3 = plus.absent_students(days=2)
    check("بحد يومين الاتنين", len(rows3) == 2 and total3 == 2, (rows3, total3))
    check("الأقدم الأول", int(rows3[0]["user_id"]) == Cc, rows3[0])

    # ---------- الأوامر
    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    check("الأمر /srsstats متسجل", any(c and "srsstats" in c for c in handlers), handlers)
    check("الأمر /absent متسجل", any(c and "absent" in c for c in handlers), handlers)

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات صحة البطاقات والغايبين ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
