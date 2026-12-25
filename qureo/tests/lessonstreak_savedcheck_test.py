#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: سلسلة الدروس /lessonstreak + المحفوظات اللي لسه بتغلط فيها /savedcheck (كوريو).

    python tests/lessonstreak_savedcheck_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-ls-")
os.environ["DB_PATH"] = str(Path(TMP) / "ls.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 211301
B = 211302


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def seen(uid, level, lesson, day):
    plus._exec("INSERT INTO lesson_progress(user_id,level,lesson,seen_at) VALUES(?,?,?,?)",
               (int(uid), int(level), int(lesson), "%s 12:00:00" % day.isoformat()))


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "بسنت"), (B, "نادر")):
        db.register_user(uid, name, "تالتة ثانوي", "معهد", "0100000000%d" % (uid % 10))
        db.touch_student(uid, name, name)
    td = plus.today()

    # ---------- سلسلة الدروس
    check("من غير دروس", "لسه ما فتحتش أي درس" in plus.lesson_streak_text(A),
          plus.lesson_streak_text(A)[:200])

    # ٣ أيام ورا بعض (النهارده، امبارح، قبله) + يوم قديم منفصل + سلسلة قديمة ٤ أيام
    for off in (0, 1, 2):
        seen(A, 1, off + 1, td - dt.timedelta(days=off))
    seen(A, 1, 9, td - dt.timedelta(days=10))
    for off in (20, 21, 22, 23):
        seen(A, 2, off - 19, td - dt.timedelta(days=off))

    d = plus.lesson_streak(A, 60)
    check("سلسلة ٣ أيام", d["streak"] == 3, d)
    check("أطول سلسلة ٤", d["best"] == 4, d["best"])
    check("٨ أيام فيها دروس", d["days"] == 8, d["days"])
    check("فتح النهارده", d["today"] is True, d["today"])

    txt = plus.lesson_streak_text(A, 60)
    check("النص فيه السلسلة", "سلسلتك" in txt, txt[:300])
    check("النص فيه أطول سلسلة", "أطول سلسلة" in txt, txt[:400])
    check("النص فيه مكملة", "مكملة" in txt, txt[:400])
    check("النص فيه كسر الرقم", "عشان تكسرها" in txt, txt[:600])

    seen(B, 1, 1, td - dt.timedelta(days=1))
    d = plus.lesson_streak(B, 60)
    check("نادر مش فاتح النهارده", d["today"] is False, d)
    check("سلسلة نادر يوم", d["streak"] == 1, d)
    txt = plus.lesson_streak_text(B, 60)
    check("النص بيحث على درس", "درس واحد بس" in txt, txt[:400])

    # ---------- المحفوظات
    check("من غير محفوظات", "مفيش أسئلة محفوظة" in plus.saved_check_text(A),
          plus.saved_check_text(A)[:200])

    for lv, qi in ((1, 2), (1, 3), (2, 5)):
        plus._exec("INSERT INTO px_saved(user_id,level,qidx,ts) VALUES(?,?,?,?)",
                   (A, lv, qi, td.isoformat() + " 12:00:00"))
    plus._exec("INSERT INTO mistakes(user_id,level,qidx,hits,mastered) VALUES(?,?,?,?,0)",
               (A, 1, 2, 3))
    plus._exec("INSERT INTO px_srs(user_id,level,qidx,reps,interval_days) VALUES(?,?,?,?,?)",
               (A, 1, 3, 4, 10))

    rows = plus.saved_check(A)
    check("٣ محفوظات", len(rows) == 3, rows)
    by = {(r["level"], r["qidx"]): r for r in rows}
    check("اللي غلطت فيه مش متقن", by[(1, 2)]["ok"] is False, by[(1, 2)])
    check("اللي راجعته متقن", by[(1, 3)]["ok"] is True, by[(1, 3)])
    check("الجديد مش متقن", by[(2, 5)]["ok"] is False, by[(2, 5)])

    txt = plus.saved_check_text(A)
    check("النص فيه العدد", "3" in txt, txt[:300])
    check("النص فيه غلطتها", "غلطتها" in txt, txt[:400])
    check("النص فيه ابدأ", "ابدأ بـ" in txt, txt[:500])

    for lv, qi in ((2, 5),):
        plus._exec("INSERT INTO px_srs(user_id,level,qidx,reps,interval_days) VALUES(?,?,?,?,?)",
                   (A, lv, qi, 5, 30))
    txt = plus.saved_check_text(A)
    check("النص فيه اتقنت", "اتقنتها" in txt, txt[:300])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات سلسلة الدروس والمحفوظات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
