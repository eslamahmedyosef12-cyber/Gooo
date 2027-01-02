#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examdrill (تدريب قبل الامتحان) + /classgap (فارقك عن الفصل) — كوريو.

    python tests/examdrill_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-drl-")
os.environ["DB_PATH"] = str(Path(TMP) / "drl.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 394511
U2 = 394512
U3 = 394513


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    for uid, nm in ((U, "يوسف"), (U2, "سارة"), (U3, "أحمد")):
        db.register_user(uid, nm, "تالتة ثانوي", "معهد", "01000000041")
        db.touch_student(uid, nm, nm)
    t = plus.today()

    # ---------- ١) مفيش بيانات خالص: بلوك تمرين سريع بس
    d = plus.exam_drill_blocks(U)
    check("١ بلوك واحد", len(d["blocks"]) == 1, d["blocks"])
    check("١ نوعه", d["blocks"][0]["k"] == "warm", d["blocks"])
    check("١ دقايق", d["mins"] == 15, d)
    check("١ مفيش امتحان", d["days"] is None, d)
    txt = plus.exam_drill_text(U)
    check("١ نص", "مفيش امتحان متسجل" in txt, txt)
    check("١ أمر", "/examdate" in txt, txt)

    # ---------- ٢) أخطاء مفتوحة
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered, seen_at) "
               "VALUES (?,?,?,?,?,?)", (U, 1, 0, 3, 0, t.isoformat()))
    d = plus.exam_drill_blocks(U)
    ks = [b["k"] for b in d["blocks"]]
    check("٢ بلوك أخطاء", "mistakes" in ks, ks)
    m = [b for b in d["blocks"] if b["k"] == "mistakes"][0]
    check("٢ العدد", m["c"] == 1, m)
    check("٢ الدقايق", m["m"] == 10, m)
    check("٢ الأمر", m["cmd"] == "/drill", m)
    check("٢ النص", "أخطاء مفتوحة" in plus.exam_drill_text(U), plus.exam_drill_text(U))

    # ---------- ٣) بطاقات مستحقة
    plus._exec("INSERT OR REPLACE INTO px_srs(user_id, level, qidx, due, reps) "
               "VALUES (?,?,?,?,?)", (U, 1, 0, t.isoformat(), 1))
    check("٣ عدّاد البطاقات", plus.srs_count(U) == 1, plus.srs_count(U))
    d = plus.exam_drill_blocks(U)
    ks = [b["k"] for b in d["blocks"]]
    check("٣ بلوك بطاقات", "cards" in ks, ks)
    c = [b for b in d["blocks"] if b["k"] == "cards"][0]
    check("٣ دقايق البطاقات", c["m"] == 8, c)

    # ---------- ٤) دروس مستحقة مراجعة
    db.mark_lesson(U, 1, 1)
    plus._exec("UPDATE lesson_progress SET seen_at=? WHERE user_id=?",
               ((t - dt.timedelta(days=12)).isoformat(), U))
    d = plus.exam_drill_blocks(U)
    ks = [b["k"] for b in d["blocks"]]
    check("٤ بلوك دروس", "lessons" in ks, ks)

    # ---------- ٥) هدف الأسبوع
    plus.set_weekly_goal(U, 4)
    d = plus.exam_drill_blocks(U)
    ks = [b["k"] for b in d["blocks"]]
    check("٥ بلوك الأسبوع", "week" in ks, ks)

    # ---------- ٦) امتحان قريب: الترتيب بيتغيّر
    plus.set_level_exam(U, 2, (t + dt.timedelta(days=1)).isoformat())
    d = plus.exam_drill_blocks(U)
    check("٦ فاضل يوم", d["days"] == 1, d)
    check("٦ الأول أخطاء", d["blocks"][0]["k"] == "mistakes", d["blocks"])
    txt = plus.exam_drill_text(U)
    check("٦ نص الأيام", "فاضل <b>1</b> يوم" in txt, txt)
    check("٦ نص الإجمالي", "إجمالي التدريب" in txt, txt)

    # ---------- ٧) امتحان النهارده
    plus.set_level_exam(U, 2, t.isoformat())
    txt = plus.exam_drill_text(U)
    check("٧ النهارده", "النهارده" in txt, txt)

    # ---------- ٨) فارق الفصل: مفيش نقاط
    g = plus.class_gap(U)
    check("٨ صفر", g["players"] == 0 and g["mine"] == 0, g)
    check("٨ نص فاضي", "محدش خد نقاط" in plus.class_gap_text(U), plus.class_gap_text(U))

    # ---------- ٩) أنا تحت المتوسط
    plus.note_event(U, "xp", "10")
    plus.note_event(U2, "xp", "40")
    plus.note_event(U3, "xp", "20")
    g = plus.class_gap(U)
    check("٩ نقاطي", g["mine"] == 10, g)
    check("٩ متوسط", int(round(g["avg"])) == 23, g)
    check("٩ مكاني", g["rank"] == 3, g)
    check("٩ فوقي", g["better"] == 2, g)
    check("٩ الأيام", g["days"] >= 1, g)
    check("٩ الفارق", g["gap_avg"] > 0, g)
    check("٩ في اليوم", g["per_day_avg"] >= 1, g)
    txt = plus.class_gap_text(U)
    check("٩ نص الفارق", "عشان توصل المتوسط" in txt, txt)
    check("٩ نص فوقي", "فوقك" in txt, txt)

    # ---------- ١٠) أنا الأول
    plus.note_event(U, "xp", "90")
    g = plus.class_gap(U)
    check("١٠ نقاطي", g["mine"] == 100, g)
    check("١٠ الأول", g["rank"] == 1, g)
    txt = plus.class_gap_text(U)
    check("١٠ نص الأول", "أعلى واحد في الفصل" in txt, txt)

    # ---------- ١١) الأوامر متسجلة
    names = [c for h in plus.command_handlers() for c in h.commands]
    for c in ("examdrill", "classgap"):
        check("أمر %s متسجل" % c, c in names, names[-6:])
    h = plus.help_lines()
    for c in ("/examdrill", "/classgap"):
        check("الدليل فيه %s" % c, c in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
