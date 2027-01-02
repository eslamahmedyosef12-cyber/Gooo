#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /mybackup (نسخة بياناتك) + /quizheat (خريطة تمارينك) — كوريو.

    python tests/mybackup_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-mb-")
os.environ["DB_PATH"] = str(Path(TMP) / "mb.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 396111


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "يوسف", "تالتة ثانوي", "معهد", "01000000058")
    db.touch_student(U, "يوسف", "يوسف")
    t = plus.today()

    # ---------- ١) ملف النسخة بيتولد
    path, name = plus.my_backup_text(U)
    check("١ الملف", bool(path), (path, name))
    check("١ الاسم", name == "my-qureo-data.txt", name)
    body = Path(path).read_text(encoding="utf-8") if path else ""
    check("١ العنوان", "نسخة بياناتي" in body, body[:80])
    check("١ التاريخ", t.isoformat() in body, body[:200])
    check("١ الاسم", "يوسف" in body, body[:200])

    # ---------- ٢) البيانات بتظهر
    db.mark_lesson(U, 1, 1)
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered, seen_at) "
               "VALUES (?,?,?,?,?,?)", (U, 1, 0, 2, 0, t.isoformat()))
    plus._exec("INSERT OR REPLACE INTO px_srs(user_id, level, qidx, due, reps) "
               "VALUES (?,?,?,?,?)", (U, 1, 0, t.isoformat(), 1))
    plus.set_level_exam(U, 2, (t + dt.timedelta(days=5)).isoformat())
    plus._exec("INSERT OR REPLACE INTO px_realexam(user_id, level, score, total, ts) "
               "VALUES (?,?,?,?,?)", (U, 1, 18, 20, "2027-01-02 10:00:00"))
    plus.set_lesson_note(U, 1, 1, "ملاحظة")
    path, name = plus.my_backup_text(U)
    body = Path(path).read_text(encoding="utf-8") if path else ""
    check("٢ الدروس", "الدروس:" in body, body)
    check("٢ الأخطاء", "الأخطاء المفتوحة:" in body, body)
    check("٢ البطاقات", "البطاقات:" in body, body)
    check("٢ الامتحانات", "امتحانات المستويات:" in body, body)
    check("٢ النتايج", "نتايج امتحانات:" in body, body)
    check("٢ الملاحظات", "الملاحظات:" in body, body)

    # ---------- ٣) خريطة التمارين: مفيش
    rows = plus.quiz_heat_rows(U, 14)
    check("٣ ١٤ يوم", len(rows) == 14, rows)
    check("٣ كله صفر", sum(r["n"] for r in rows) == 0, rows)
    txt = plus.quiz_heat_text(U, 14)
    check("٣ نص", "مفيش إجابات" in txt, txt)

    # ---------- ٤) إجابات النهارده
    for q in range(4):
        plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id, level, qidx, correct, answered_at) "
                   "VALUES (?,?,?,?,?)",
                   (U, 1, q, 1 if q < 3 else 0, t.isoformat() + " 10:00:00"))
    rows = plus.quiz_heat_rows(U, 14)
    today_row = rows[-1]
    check("٤ النهارده", today_row["d"] == t.isoformat(), today_row)
    check("٤ العدد", today_row["n"] == 4, today_row)
    check("٤ الدقة", today_row["acc"] == 75, today_row)
    txt = plus.quiz_heat_text(U, 14)
    check("٤ نص", "خريطة تمارينك" in txt, txt)
    check("٤ نص العدد", "<b>4</b> سؤال" in txt, txt)
    check("٤ نص الدقة", "دقة 75%" in txt, txt)
    check("٤ نص أفضل يوم", "أكتر يوم حللت فيه" in txt)

    # ---------- ٥) إجابة يوم قديم بره النافذة
    plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id, level, qidx, correct, answered_at) "
               "VALUES (?,?,?,?,?)", (U, 2, 0, 1, (t - dt.timedelta(days=40)).isoformat() + " 10:00:00"))
    rows = plus.quiz_heat_rows(U, 14)
    check("٥ بره النافذة", sum(r["n"] for r in rows) == 4, rows)
    rows40 = plus.quiz_heat_rows(U, 45)
    check("٥ ٤٥ يوم", sum(r["n"] for r in rows40) == 5, rows40)

    # ---------- ٦) الأوامر متسجلة
    names = [c for h in plus.command_handlers() for c in h.commands]
    for c in ("mybackup", "quizheat"):
        check("أمر %s متسجل" % c, c in names, names[-6:])
    h = plus.help_lines()
    for c in ("/mybackup", "/quizheat"):
        check("الدليل فيه %s" % c, c in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
