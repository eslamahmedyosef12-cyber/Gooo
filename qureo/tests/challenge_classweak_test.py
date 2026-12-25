#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: تحدي شخصي /challenge + أضعف مستويات الفصل /classweak (كوريو).

    python tests/challenge_classweak_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-ch-")
os.environ["DB_PATH"] = str(Path(TMP) / "ch.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 211501
B = 211502
C = 211503


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def answer(uid, kind, data, ts):
    plus._exec("INSERT INTO px_events(user_id,kind,data,ts) VALUES(?,?,?,?)",
               (uid, kind, data, ts))


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "دعاء"), (B, "فادي"), (C, "هاني")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "0100000000%d" % (uid % 10))
        db.touch_student(uid, name, name)
    td = plus.today()

    # ---------- التحدي الشخصي
    check("من غير تحدي", "مفيش تحدي شغال" in plus.challenge_text(A),
          plus.challenge_text(A)[:200])

    ok, msg = plus.set_challenge(A, "abc")
    check("نص مرفوض", ok is False, msg)
    ok, msg = plus.set_challenge(A, "2")
    check("هدف صغير مرفوض", ok is False, msg)
    ok, msg = plus.set_challenge(A, "30")
    check("هدف ٣٠ اتظبط", ok is True and "30" in msg, msg)

    d = plus.challenge_state(A)
    check("الهدف ٣٠", d["goal"] == 30, d)
    check("٣ أيام", d["days"] == 3, d["days"])
    check("بدأ النهارده", d["start"] == td.isoformat(), d["start"])
    check("التحدي شغال", d["active"] is True, d)
    check("٠ عملت", d["done"] == 0, d["done"])

    now_ts = td.isoformat() + " 12:00:00"
    for i in range(12):
        answer(A, "daily_answer", "lv1:ok", now_ts)
    d = plus.challenge_state(A)
    check("١٢ سؤال", d["done"] == 12, d["done"])
    check("٤٠٪", d["pct"] == 40, d["pct"])
    check("فاضل ١٨", d["left"] == 18, d["left"])

    txt = plus.challenge_text(A)
    check("النص فيه الهدف", "30" in txt, txt[:300])
    check("النص فيه فاضل", "فاضل" in txt, txt[:400])
    check("النص فيه في اليوم", "في اليوم" in txt, txt[:500])

    for i in range(18):
        answer(A, "srs_answer", "ok", now_ts)
    txt = plus.challenge_text(A)
    check("النص فيه خلصت التحدي", "خلّصت التحدي" in txt, txt[:400])

    ok, msg = plus.set_challenge(A, "0")
    check("إلغاء التحدي", ok is True and plus.challenge_state(A)["goal"] == 0, msg)

    # ---------- أضعف مستويات الفصل
    check("من غير إجابات", "مفيش إجابات كفاية" in plus.class_weak_text(),
          plus.class_weak_text()[:200])

    for uid in (A, B, C):
        for q in range(12):
            plus._exec("INSERT INTO quiz_answers(user_id,level,qidx,correct) VALUES(?,?,?,?)",
                       (uid, 1, q, 1 if q < 3 else 0))
    for q in range(12):
        plus._exec("INSERT INTO quiz_answers(user_id,level,qidx,correct) VALUES(?,?,?,?)",
                   (A, 2, q, 1))

    rows = plus.class_weak()
    levels = [r["level"] for r in rows]
    check("مستويين", len(rows) == 2, rows)
    check("مستوى ١ أضعف", levels[0] == 1, levels)
    one = [r for r in rows if r["level"] == 1][0]
    check("دقة مستوى ١ = ٢٥٪", int(round(one["acc"])) == 25, one["acc"])
    check("٣ طلاب جاوبوا", one["students"] == 3, one["students"])
    check("مستوى ٢ دقته ١٠٠", int(round([r for r in rows if r["level"] == 2][0]["acc"])) == 100,
          rows)

    txt = plus.class_weak_text()
    check("النص فيه مستوى ١", "مستوى 1" in txt, txt[:300])
    check("النص فيه ابدأ", "ابدأ بـ" in txt, txt[:500])
    check("النص فيه topmissed", "topmissed" in txt, txt[:600])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات التحدي الشخصي وأضعف المستويات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
