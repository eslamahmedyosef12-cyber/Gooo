#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /cardpace (وتيرة البطاقات) + /mistakeweek (أخطاء الأسبوع) — كوريو.

    python tests/cardpace_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-cp-")
os.environ["DB_PATH"] = str(Path(TMP) / "cp.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 394811


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "يوسف", "تالتة ثانوي", "معهد", "01000000044")
    db.touch_student(U, "يوسف", "يوسف")
    t = plus.today()

    # ---------- ١) مفيش بطاقات
    b = plus.card_pace(U)
    check("١ صفر", b["total"] == 0 and b["due"] == 0, b)
    txt = plus.card_pace_text(U)
    check("١ نص", "مفيش بطاقات لسه" in txt, txt)

    # ---------- ٢) بطاقات مستحقة
    for q in range(6):
        due = t.isoformat() if q < 4 else (t + dt.timedelta(days=3)).isoformat()
        plus._exec("INSERT OR REPLACE INTO px_srs(user_id, level, qidx, due, reps) "
                   "VALUES (?,?,?,?,?)", (U, 1, q, due, 1 if q < 2 else 0))
    b = plus.card_pace(U)
    check("٢ الإجمالي", b["total"] == 6, b)
    check("٢ المستحق", b["due"] == 4, b)
    check("٢ المتمرن", b["practiced"] == 2, b)
    txt = plus.card_pace_text(U)
    check("٢ نص", "مستحقة النهارده" in txt, txt)

    # ---------- ٣) مع امتحان: وتيرة في اليوم
    plus.set_exam_date(U, (t + dt.timedelta(days=2)).isoformat())
    b = plus.card_pace(U)
    check("٣ الأيام", b["days"] == 2, b)
    check("٣ في اليوم", b["per_day"] == 2, b)
    txt = plus.card_pace_text(U)
    check("٣ نص في اليوم", "<b>2</b> بطاقة في اليوم" in txt, txt)

    # ---------- ٤) امتحان النهارده
    plus.set_exam_date(U, t.isoformat())
    txt = plus.card_pace_text(U)
    check("٤ النهارده", "امتحانك النهارده" in txt, txt)

    # ---------- ٥) مفيش مستحق
    plus._exec("UPDATE px_srs SET due=? WHERE user_id=?", ((t + dt.timedelta(days=5)).isoformat(), U))
    b = plus.card_pace(U)
    check("٥ مفيش مستحق", b["due"] == 0, b)
    txt = plus.card_pace_text(U)
    check("٥ نص مستحق", "مفيش مستحق النهارده" in txt, txt)

    # ---------- ٦) أخطاء الأسبوع: مفيش
    rows = plus.mistake_week_rows(U)
    check("٦ سبع أيام", len(rows) == 7, rows)
    check("٦ كله صفر", sum(r["n"] for r in rows) == 0, rows)
    txt = plus.mistake_week_text(U)
    check("٦ نص", "مفيش أخطاء جديدة" in txt, txt)

    # ---------- ٧) أخطاء على أيام مختلفة
    for q, back in ((0, 0), (1, 0), (2, 2), (3, 5)):
        day = (t - dt.timedelta(days=back)).isoformat()
        plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered, seen_at) "
                   "VALUES (?,?,?,?,?,?)", (U, 1, q, 1, 0, day))
    rows = plus.mistake_week_rows(U)
    got = {r["d"]: r["n"] for r in rows}
    check("٧ النهارده", got[t.isoformat()] == 2, got)
    check("٧ قبل يومين", got[(t - dt.timedelta(days=2)).isoformat()] == 1, got)
    check("٧ قبل ٥ أيام", got[(t - dt.timedelta(days=5)).isoformat()] == 1, got)
    check("٧ الإجمالي", sum(got.values()) == 4, got)
    txt = plus.mistake_week_text(U)
    check("٧ نص الإجمالي", "أخطاء جديدة: <b>4</b>" in txt, txt)
    check("٧ نص أكتر يوم", "أكتر يوم" in txt, txt)
    check("٧ نص المفتوح", "مفتوح عندك دلوقتي: <b>4</b>" in txt, txt)

    # ---------- ٨) خطأ قديم بره النافذة
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered, seen_at) "
               "VALUES (?,?,?,?,?,?)", (U, 1, 9, 1, 0, (t - dt.timedelta(days=20)).isoformat()))
    rows = plus.mistake_week_rows(U)
    check("٨ القديم مش محسوب", sum(r["n"] for r in rows) == 4, rows)
    rows30 = plus.mistake_week_rows(U, 30)
    check("٨ ٣٠ يوم", sum(r["n"] for r in rows30) == 5, rows30)

    # ---------- ٩) الأوامر متسجلة
    names = [c for h in plus.command_handlers() for c in h.commands]
    for c in ("cardpace", "mistakeweek"):
        check("أمر %s متسجل" % c, c in names, names[-6:])
    h = plus.help_lines()
    for c in ("/cardpace", "/mistakeweek"):
        check("الدليل فيه %s" % c, c in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
