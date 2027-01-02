#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /studywarn (تنبيه المذاكرة) + /reviewfile (ملف مراجعة الأسبوع) — كوريو.

    python tests/studywarn_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-swn-")
os.environ["DB_PATH"] = str(Path(TMP) / "swn.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 394101


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "يوسف", "تالتة ثانوي", "معهد", "01000000040")
    db.touch_student(U, "يوسف", "يوسف")
    t = plus.today()

    # ---------- ١) تنبيه: مفيش مذاكرة خالص
    b = plus.study_warn(U)
    check("١ صفر", b["today"] == 0, b)
    txt = plus.study_warn_text(U)
    check("١ نص", "لسه ما سجلتش" in txt, txt)
    check("١ أمر", "/timer start" in txt, txt)

    # ---------- ٢) مذاكرة النهارده
    plus.note_event(U, "study_minutes", "20")
    b = plus.study_warn(U)
    check("٢ الدقايق", b["today"] == 20, b)
    txt = plus.study_warn_text(U)
    check("٢ نص", "سجلت <b>20</b> دقيقة" in txt, txt)
    check("٢ الهدف مش متحدد", "على هدفك" not in txt, txt)

    # ---------- ٣) هدف الدقايق
    plus.set_timer_goal(U, 60)
    txt = plus.study_warn_text(U)
    check("٣ نص فاضل", "فاضل <b>40</b>" in txt, txt)

    # ---------- ٤) يوم قديم بس (النهارده فاضي)
    plus._exec("UPDATE px_events SET ts=? WHERE user_id=? AND kind='study_minutes'",
               ((dt.datetime.utcnow() - dt.timedelta(days=2)).strftime("%Y-%m-%d %H:%M:%S"), U))
    b = plus.study_warn(U)
    check("٤ النهارده صفر", b["today"] == 0, b)
    check("٤ آخر يوم", b["last_day"] != "", b)
    txt = plus.study_warn_text(U)
    check("٤ نص آخر يوم", "آخر يوم سجلت فيه" in txt, txt)
    check("٤ اقتراح", "60" in txt, txt)

    # ---------- ٥) ملف المراجعة
    plus.db.mark_lesson(U, 1, 1)
    plus._exec("UPDATE lesson_progress SET seen_at=? WHERE user_id=?",
               ((t - dt.timedelta(days=10)).isoformat(), U))
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered, seen_at) "
               "VALUES (?,?,?,?,?,?)", (U, 1, 0, 2, 0, t.isoformat()))
    plus.set_level_exam(U, 2, (t + dt.timedelta(days=5)).isoformat())
    path, name = plus.review_week_file(U)
    check("٥ الملف", bool(path), (path, name))
    check("٥ الاسم", name == "review-week.txt", name)
    body = Path(path).read_text(encoding="utf-8") if path else ""
    check("٥ العنوان", "مراجعة الأسبوع" in body, body[:80])
    check("٥ الدروس", "دروس مستحقة المراجعة: 1" in body, body)
    check("٥ الأخطاء", "أخطاء مفتوحة: 1" in body, body)
    check("٥ الامتحان", "مستوى 2" in body, body)

    # ---------- ٦) الأوامر متسجلة
    names = [c for h in plus.command_handlers() for c in h.commands]
    for c in ("studywarn", "reviewfile"):
        check("أمر %s متسجل" % c, c in names, names[-6:])
    h = plus.help_lines()
    for c in ("/studywarn", "/reviewfile"):
        check("الدليل فيه %s" % c, c in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
