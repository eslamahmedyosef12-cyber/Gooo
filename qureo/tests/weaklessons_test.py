#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /weaklessons (أضعف الدروس) + /challengenext (بعد كده في الترتيب) — كوريو.

    python tests/weaklessons_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-wl-")
os.environ["DB_PATH"] = str(Path(TMP) / "wl.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 378701
U2 = 378702


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((U, "يوسف"), (U2, "زميل")):
        db.register_user(uid, name, "تالتة ثانوي", "معهد", "0100000000%d" % (uid % 10))
        db.touch_student(uid, name, name)
    t = plus.today()

    # ---------- ١) مفيش تمارين معلّمة
    check("١ فاضي", plus.weak_lesson_rows(U) == [], plus.weak_lesson_rows(U))
    check("١ نص", "مفيش دروس" in plus.weak_lessons_text(U), plus.weak_lessons_text(U))

    # ---------- ٢) تمارين «محتاج مراجعة»
    for ex in range(3):
        plus._exec("INSERT OR REPLACE INTO exercise_marks(user_id, level, lesson, ex_index, mark, ts) "
                   "VALUES (?,?,?,?,?,?)", (U, 1, 2, ex, "review", t.isoformat()))
    plus._exec("INSERT OR REPLACE INTO exercise_marks(user_id, level, lesson, ex_index, mark, ts) "
               "VALUES (?,?,?,?,?,?)", (U, 1, 1, 0, "review", t.isoformat()))
    plus._exec("INSERT OR REPLACE INTO exercise_marks(user_id, level, lesson, ex_index, mark, ts) "
               "VALUES (?,?,?,?,?,?)", (U, 1, 1, 1, "ok", t.isoformat()))
    rows = plus.weak_lesson_rows(U)
    check("٢ صفين", len(rows) == 2, rows)
    check("٢ الأكتر الأول", rows and rows[0]["lesson"] == 2 and rows[0]["n"] == 3, rows)
    check("٢ التاني", rows and rows[1]["lesson"] == 1 and rows[1]["n"] == 1, rows)
    txt = plus.weak_lessons_text(U)
    check("٢ نص", "<b>3</b>" not in txt or "3 تمرين" in txt, txt)
    check("٢ نص الأمر", "/lesson 1 2" in txt, txt)

    # ---------- ٣) تمارين مش «محتاج مراجعة» مش بتتحسب
    plus._exec("INSERT OR REPLACE INTO exercise_marks(user_id, level, lesson, ex_index, mark, ts) "
               "VALUES (?,?,?,?,?,?)", (U, 2, 1, 0, "ok", t.isoformat()))
    rows = plus.weak_lesson_rows(U)
    check("٣ لسه صفين", len(rows) == 2, rows)

    # ---------- ٤) تحدي الفصل: مش مشارك
    c = plus.challenge_next(U)
    check("٤ مش مشارك", c["mine"] is None, c)
    check("٤ نص", "لسه ما شاركتش" in plus.challenge_next_text(U), plus.challenge_next_text(U))

    # ---------- ٥) مشارك في المركز التاني
    plus._exec("INSERT OR REPLACE INTO px_events(user_id, ts, kind, data) VALUES (?,?,?,?)",
               (U2, t.isoformat() + " 09:00:00", "qotd", "ok"))
    plus._exec("INSERT OR REPLACE INTO px_events(user_id, ts, kind, data) VALUES (?,?,?,?)",
               (U2, t.isoformat() + " 09:01:00", "qotd", "ok"))
    plus._exec("INSERT OR REPLACE INTO px_events(user_id, ts, kind, data) VALUES (?,?,?,?)",
               (U, t.isoformat() + " 09:02:00", "qotd", "ok"))
    c = plus.challenge_next(U)
    check("٥ المركز", c["rank"] == 2, c)
    check("٥ اللي فوق", c["above"] and int(c["above"]["uid"]) == U2, c)
    txt = plus.challenge_next_text(U)
    check("٥ نص الترتيب", "انت رقم <b>2</b>" in txt, txt)
    check("٥ نص الفارق", "إجابة صح وتعديه" in txt, txt)

    # ---------- ٦) الأول في الترتيب
    for extra in ("09:03:00", "09:04:00"):
        plus._exec("INSERT OR REPLACE INTO px_events(user_id, ts, kind, data) VALUES (?,?,?,?)",
                   (U, t.isoformat() + " " + extra, "qotd", "ok"))
    c = plus.challenge_next(U)
    check("٦ الأول", c["rank"] == 1 and c["above"] is None, c)
    check("٦ نص الأول", "مفيش حد فوقك" in plus.challenge_next_text(U), plus.challenge_next_text(U))

    # ---------- ٧) الأوامر متسجلة
    names = [c for h in plus.command_handlers() for c in h.commands]
    for c in ("weaklessons", "challengenext"):
        check("أمر %s متسجل" % c, c in names, names[-6:])
    h = plus.help_lines()
    for c in ("/weaklessons", "/challengenext"):
        check("الدليل فيه %s" % c, c in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
