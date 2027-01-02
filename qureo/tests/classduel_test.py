#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /classduel (تحدي الفصل) + /mistakesplan (خطة الغلطات) — كوريو.

    python tests/classduel_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-cd-")
os.environ["DB_PATH"] = str(Path(TMP) / "cd.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 396411
U2 = 396412
U3 = 396413


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "يوسف", "تالتة ثانوي", "معهد", "01000000063")
    db.touch_student(U, "يوسف", "يوسف")
    db.register_user(U2, "سارة", "تالتة ثانوي", "معهد", "01000000064")
    db.touch_student(U2, "سارة", "سارة")
    db.register_user(U3, "أحمد", "تالتة ثانوي", "معهد", "01000000065")
    db.touch_student(U3, "أحمد", "أحمد")
    t = plus.today()

    # ---------- ١) تحدي الفصل — مفيش نقاط
    rows = plus.class_duel_rows()
    check("١ فاضي", rows == [], rows)
    txt = plus.class_duel_text(U)
    check("١ العنوان", "تحدي الفصل" in txt, txt[:80])
    check("١ مفيش", "مفيش نقاط" in txt, txt)

    # ---------- ٢) ترتيب
    w0 = plus.week_start()
    d0 = plus.day_bounds(w0)[0]
    for uid, xp in ((U, 30), (U2, 70), (U3, 10)):
        plus._exec("INSERT INTO px_events(user_id, kind, data, ts) VALUES (?,?,?,?)",
                   (uid, "xp", "quiz:%d" % xp, d0))
    rows = plus.class_duel_rows()
    check("٢ ترتيب", [r[0] for r in rows] == [U2, U, U3], rows)
    check("٢ النقاط", rows[0][1] == 70, rows)
    check("٢ الاسم", rows[0][2] == "سارة", rows)
    txt = plus.class_duel_text(U)
    check("٢ سارة الأول", "سارة" in txt, txt)
    check("٢ انا", "← انت" in txt, txt)
    check("٢ مركزي", "مركزك" in txt, txt)
    check("٢ الفجوة", "فاضلك" in txt and "سارة" in txt, txt)

    # ---------- ٣) انا الأول
    plus._exec("INSERT INTO px_events(user_id, kind, data, ts) VALUES (?,?,?,?)",
               (U, "xp", "quiz:100", d0))
    txt = plus.class_duel_text(U)
    check("٣ الأول", "انت الأول" in txt, txt)

    # ---------- ٤) خطة الغلطات — مفيش
    b = plus.mistakes_plan_rows(U)
    check("٤ فاضي", b == [], b)
    txt = plus.mistakes_plan_text(U)
    check("٤ العنوان", "خطة الغلطات" in txt, txt[:80])
    check("٤ نضيف", "كله نضيف" in txt, txt)

    # ---------- ٥) غلطات مفتوحة ومتقنة
    for i in range(3):
        plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered, seen_at) "
                   "VALUES (?,?,?,?,?,?)", (U, 1, i, 2, 0, t.isoformat()))
    for i in range(2):
        plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered, seen_at) "
                   "VALUES (?,?,?,?,?,?)", (U, 3, i, 1, 0, (t - dt.timedelta(days=3)).isoformat()))
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered, seen_at) "
               "VALUES (?,?,?,?,?,?)", (U, 2, 0, 5, 1, t.isoformat()))
    b = plus.mistakes_plan_rows(U)
    check("٥ مستويين", len(b) == 2, b)
    check("٥ الأكبر الأول", b[0]["level"] == 1, b)
    check("٥ عدد المستوى ١", b[0]["n"] == 3, b)
    check("٥ المتوسط", abs(b[0]["per"] - 2.0) < 0.01, b)
    check("٥ المتقنة بره", all(r["level"] != 2 for r in b), b)
    txt = plus.mistakes_plan_text(U)
    check("٥ المجموع", "5" in txt, txt)
    check("٥ المستويات", "2" in txt, txt)
    check("٥ الاقتراح", "mistakesheet" in txt, txt)
    check("٥ التكرار", "بتتكرر" in txt, txt)

    # ---------- ٦) الأوامر
    cmds = set()
    for h in plus.command_handlers():
        cmds.update(h.commands)
    check("٦ classduel", "classduel" in cmds, "")
    check("٦ mistakesplan", "mistakesplan" in cmds, "")
    check("٦ القديم", "examready" in cmds, "")

    print()
    if FAILS:
        print("فشل %d" % len(FAILS))
        return 1
    print("كله تمام ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
