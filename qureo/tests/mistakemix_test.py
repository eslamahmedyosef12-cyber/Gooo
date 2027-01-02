#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /mistakemix (أخطاؤك على المستويات) + /classquiz (سلم الفصل) — كوريو.

    python tests/mistakemix_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-mm-")
os.environ["DB_PATH"] = str(Path(TMP) / "mm.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 394911
U2 = 394912
U3 = 394913
U4 = 394914


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    for uid, nm in ((U, "يوسف"), (U2, "سارة"), (U3, "أحمد"), (U4, "منى")):
        db.register_user(uid, nm, "تالتة ثانوي", "معهد", "01000000045")
        db.touch_student(uid, nm, nm)
    t = plus.today()

    # ---------- ١) مفيش أخطاء
    check("١ فاضي", plus.mistake_mix_rows(U) == [], plus.mistake_mix_rows(U))
    txt = plus.mistake_mix_text(U)
    check("١ نص", "مفيش أخطاء مفتوحة" in txt, txt)

    # ---------- ٢) أخطاء على مستويين
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered, seen_at) "
               "VALUES (?,?,?,?,?,?)", (U, 1, 0, 3, 0, (t - dt.timedelta(days=4)).isoformat()))
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered, seen_at) "
               "VALUES (?,?,?,?,?,?)", (U, 1, 1, 1, 0, t.isoformat()))
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered, seen_at) "
               "VALUES (?,?,?,?,?,?)", (U, 2, 0, 2, 0, t.isoformat()))
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered, seen_at) "
               "VALUES (?,?,?,?,?,?)", (U, 2, 1, 1, 1, t.isoformat()))  # مقفول
    rows = plus.mistake_mix_rows(U)
    check("٢ مستويين", len(rows) == 2, rows)
    check("٢ الأول الأكتر", rows[0]["lv"] == 1 and rows[0]["n"] == 2, rows)
    check("٢ التاني", rows[1]["lv"] == 2 and rows[1]["n"] == 1, rows)
    check("٢ المقفول مش محسوب", sum(r["n"] for r in rows) == 3, rows)
    check("٢ أكتر تكرار", rows[0]["worst"] == 3, rows)
    check("٢ أقدم تاريخ", rows[0]["oldest"] == (t - dt.timedelta(days=4)).isoformat(), rows)
    txt = plus.mistake_mix_text(U)
    check("٢ نص الإجمالي", "مفتوح عندك <b>3</b> سؤال" in txt, txt)
    check("٢ نص البدء", "ابدأ بمستوى" in txt, txt)

    # ---------- ٣) سلم الفصل: مفيش نقاط
    g = plus.class_quiz(U)
    check("٣ صفر", g["mine"] == 0 and g["players"] == 0, g)
    check("٣ نص فاضي", "محدش خد نقاط" in plus.class_quiz_text(U), plus.class_quiz_text(U))

    # ---------- ٤) سلم فيه ٣ لاعبين وأنا الرابع
    plus.note_event(U2, "xp", "50")
    plus.note_event(U3, "xp", "40")
    plus.note_event(U4, "xp", "30")
    plus.note_event(U, "xp", "10")
    g = plus.class_quiz(U)
    check("٤ التوب", g["top"] == [50, 40, 30], g)
    check("٤ مشاركين", g["players"] == 4, g)
    check("٤ مكاني", g["rank"] == 4, g)
    check("٤ محتاج للتوب", g["need_top3"] == 21, g)
    check("٤ محتاج للأول", g["need_first"] == 41, g)
    check("٤ في اليوم", g["per_day"] >= 1, g)
    txt = plus.class_quiz_text(U)
    check("٤ نص التوب", "🥇 <b>50 XP</b>" in txt, txt)
    check("٤ نص محتاج", "عشان تدخل التوب ٣" in txt, txt)

    # ---------- ٥) أنا في التوب ٣
    plus.note_event(U, "xp", "40")
    g = plus.class_quiz(U)
    check("٥ نقاطي", g["mine"] == 50, g)
    check("٥ مفيش احتياج", g["need_top3"] == 0, g)
    txt = plus.class_quiz_text(U)
    check("٥ نص في التوب", "انت في التوب ٣" in txt, txt)

    # ---------- ٦) أنا الأول
    plus.note_event(U, "xp", "30")
    g = plus.class_quiz(U)
    check("٦ الأول", g["mine"] == 80, g)
    check("٦ مفيش احتياج للأول", g["need_first"] == 0, g)
    txt = plus.class_quiz_text(U)
    check("٦ نص الأول", "انت في التوب ٣" in txt, txt)

    # ---------- ٧) الأوامر متسجلة
    names = [c for h in plus.command_handlers() for c in h.commands]
    for c in ("mistakemix", "classquiz"):
        check("أمر %s متسجل" % c, c in names, names[-6:])
    h = plus.help_lines()
    for c in ("/mistakemix", "/classquiz"):
        check("الدليل فيه %s" % c, c in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
