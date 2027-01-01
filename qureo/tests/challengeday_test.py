#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /challengeday (هدف التحدي اليومي) + /parentslip (نص قصير للأهل) — كوريو.

    python tests/challengeday_test.py
"""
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
U = 379801


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "يوسف", "تالتة ثانوي", "معهد", "01000000007")
    db.touch_student(U, "يوسف", "يوسف")
    t = plus.today()

    # ---------- ١) مفيش هدف
    b = plus.challenge_day_board(U)
    check("١ الهدف صفر", b["goal"] == 0, b)
    check("١ نص", "مفيش هدف متحدد" in plus.challenge_day_text(U), plus.challenge_day_text(U))

    # ---------- ٢) هدف متحدد
    ok, msg = plus.set_class_quest(5)
    check("٢ اتحدد", ok, msg)
    b = plus.challenge_day_board(U)
    check("٢ الهدف", b["goal"] == 5, b)
    check("٢ مفيش إجابات", b["total"] == 0 and b["mine_today"] == 0, b)
    check("٢ محتاجين النهارده", b["need_today"] is not None and b["need_today"] >= 1, b)
    txt = plus.challenge_day_text(U)
    check("٢ نص اليوم", "محتاجين" in txt, txt)

    # ---------- ٣) إجابات النهارده
    for i in range(2):
        plus._exec("INSERT INTO px_events(user_id, ts, kind, data) VALUES (?,?,?,?)",
                   (U, t.isoformat() + " 10:0%d:00" % i, "qotd", "ok"))
    b = plus.challenge_day_board(U)
    check("٣ الفصل", b["total"] == 2, b)
    check("٣ بتاعي", b["mine_today"] == 2, b)
    txt = plus.challenge_day_text(U)
    check("٣ نص بتاعي", "انت جبت النهارده: <b>2</b>" in txt, txt)

    # ---------- ٤) إجابة غلط مش بتتحسب
    plus._exec("INSERT INTO px_events(user_id, ts, kind, data) VALUES (?,?,?,?)",
               (U, t.isoformat() + " 10:05:00", "qotd", "bad"))
    b = plus.challenge_day_board(U)
    check("٤ الغلط برّا", b["total"] == 2 and b["mine_today"] == 2, b)

    # ---------- ٥) الهدف اتحقق
    plus.set_class_quest(2)
    b = plus.challenge_day_board(U)
    check("٥ خلص", b["done"] is True, b)
    check("٥ نص خلص", "خلّص الهدف" in plus.challenge_day_text(U), plus.challenge_day_text(U))

    # ---------- ٦) نص قصير للأهل
    txt = plus.parent_slip_text(U)
    check("٦ عنوان", "نص قصير للأهل" in txt, txt)
    check("٦ السطر", "تقرير الأسبوع:" in txt, txt)
    check("٦ الأمر", "/parentweekfile" in txt, txt)
    plus.set_level_exam(U, 2, (t.__class__.fromordinal(t.toordinal() + 3)).isoformat())
    txt = plus.parent_slip_text(U)
    check("٦ الامتحان", "مستوى 2" in txt, txt)

    # ---------- ٧) الأوامر متسجلة
    names = [c for h in plus.command_handlers() for c in h.commands]
    for c in ("challengeday", "parentslip"):
        check("أمر %s متسجل" % c, c in names, names[-6:])
    h = plus.help_lines()
    for c in ("/challengeday", "/parentslip"):
        check("الدليل فيه %s" % c, c in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
