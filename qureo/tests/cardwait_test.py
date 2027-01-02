#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /cardwait (بطاقات متأخرة) + /levelfit (مستواك مناسب؟) — كوريو.

    python tests/cardwait_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-cw-")
os.environ["DB_PATH"] = str(Path(TMP) / "cw.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 395311


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "يوسف", "تالتة ثانوي", "معهد", "01000000049")
    db.touch_student(U, "يوسف", "يوسف")
    t = plus.today()

    # ---------- ١) مفيش بطاقات
    b = plus.card_wait(U)
    check("١ صفر", b["late"] == 0, b)
    txt = plus.card_wait_text(U)
    check("١ نص", "مفيش بطاقة متأخرة" in txt, txt)

    # ---------- ٢) بطاقة مستحقة النهارده (مش متأخرة)
    plus._exec("INSERT OR REPLACE INTO px_srs(user_id, level, qidx, due, reps) "
               "VALUES (?,?,?,?,?)", (U, 1, 0, t.isoformat(), 1))
    b = plus.card_wait(U)
    check("٢ مش متأخرة", b["late"] == 0, b)
    check("٢ مستحق النهارده", b["due_today"] == 1, b)

    # ---------- ٣) بطاقة متأخرة ٢٠ يوم
    old = (t - dt.timedelta(days=20)).isoformat()
    plus._exec("INSERT OR REPLACE INTO px_srs(user_id, level, qidx, due, reps) "
               "VALUES (?,?,?,?,?)", (U, 1, 1, old, 2))
    b = plus.card_wait(U)
    check("٣ متأخرة واحدة", b["late"] == 1, b)
    check("٣ أقدم تاريخ", b["oldest"] == old, b)
    check("٣ العمر", b["age"] == 20, b)
    check("٣ المستوى", b["levels"][0]["lv"] == 1, b)
    txt = plus.card_wait_text(U)
    check("٣ نص", "مستحقة من أكتر من <b>7</b> يوم" in txt, txt)
    check("٣ نص أقدم", "أقدم واحدة مستحقة من <b>20</b> يوم" in txt, txt)

    # ---------- ٤) عتبة مختلفة
    b = plus.card_wait(U, 25)
    check("٤ عتبة ٢٥", b["late"] == 0, b)

    # ---------- ٥) بطاقات على مستويين
    plus._exec("INSERT OR REPLACE INTO px_srs(user_id, level, qidx, due, reps) "
               "VALUES (?,?,?,?,?)", (U, 2, 0, (t - dt.timedelta(days=9)).isoformat(), 1))
    b = plus.card_wait(U)
    check("٥ متأخرتين", b["late"] == 2, b)
    check("٥ مستويين", len(b["levels"]) == 2, b)
    check("٥ الأكتر الأول", b["levels"][0]["n"] >= 1, b)

    # ---------- ٦) دقة المستويات: مفيش إجابات
    check("٦ فاضي", plus.level_fit_rows(U) == [], plus.level_fit_rows(U))
    txt = plus.level_fit_text(U)
    check("٦ نص", "مفيش إجابات مسجلة" in txt, txt)

    # ---------- ٧) دقة عالية في المستوى الأعلى
    for q in range(6):
        plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id, level, qidx, correct) "
                   "VALUES (?,?,?,?)", (U, 2, q, 1 if q < 5 else 0))
    rows = plus.level_fit_rows(U)
    check("٧ صف واحد", len(rows) == 1 and rows[0]["lv"] == 2, rows)
    check("٧ الدقة", rows[0]["acc"] == 83, rows)
    txt = plus.level_fit_text(U)
    check("٧ نص متوسط", "متوسطة" in txt or "عالية" in txt, txt)

    # ---------- ٨) دقة واطية
    for q in range(6, 12):
        plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id, level, qidx, correct) "
                   "VALUES (?,?,?,?)", (U, 3, q, 0))
    rows = plus.level_fit_rows(U)
    check("٨ المستوى ٣ الأول", rows[0]["lv"] == 3, rows)
    check("٨ دقة صفر", rows[0]["acc"] == 0, rows)
    txt = plus.level_fit_text(U)
    check("٨ نص تحذير", "أقل من ٧٠" in txt, txt)
    check("٨ أمر", "/lessonmap 3" in txt, txt)

    # ---------- ٩) إجابات قليلة
    plus._exec("DELETE FROM quiz_answers WHERE user_id=? AND level=3", (U,))
    plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id, level, qidx, correct) "
               "VALUES (?,?,?,?)", (U, 3, 0, 0))
    txt = plus.level_fit_text(U)
    check("٩ نص قليل", "محتاج تحل شوية أسئلة" in txt, txt)

    # ---------- ١٠) الأوامر متسجلة
    names = [c for h in plus.command_handlers() for c in h.commands]
    for c in ("cardwait", "levelfit"):
        check("أمر %s متسجل" % c, c in names, names[-6:])
    h = plus.help_lines()
    for c in ("/cardwait", "/levelfit"):
        check("الدليل فيه %s" % c, c in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
