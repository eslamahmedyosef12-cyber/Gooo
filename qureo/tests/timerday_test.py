#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /timerday (هدف دقايق النهارده) + /classstudy (دقايق الفصل) — كوريو.

    python tests/timerday_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-td2-")
os.environ["DB_PATH"] = str(Path(TMP) / "td2.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 391901
U2 = 391902


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    for uid, nm in ((U, "يوسف"), (U2, "زميل")):
        db.register_user(uid, nm, "تالتة ثانوي", "معهد", "0100000002%d" % (uid % 10))
        db.touch_student(uid, nm, nm)

    # ---------- ١) مفيش هدف ولا دقايق
    check("١ الهدف صفر", plus.timer_goal(U) == 0, plus.timer_goal(U))
    b = plus.timer_day_board(U)
    check("١ صفر دقيقة", b["min"] == 0, b)
    txt = plus.timer_day_text(U)
    check("١ نص", "حدد هدف" in txt, txt)

    # ---------- ٢) تحديد هدف
    ok, msg = plus.set_timer_goal(U, 60)
    check("٢ اتحدد", ok and "60" in msg, msg)
    check("٢ القيمة", plus.timer_goal(U) == 60, plus.timer_goal(U))
    check("٢ رفض", plus.set_timer_goal(U, 9999)[0] is False, plus.set_timer_goal(U, 9999))

    # ---------- ٣) دقايق النهارده
    plus.note_event(U, "study_minutes", "25")
    b = plus.timer_day_board(U)
    check("٣ الدقايق", b["min"] == 25, b)
    check("٣ النسبة", b["pct"] == 42, b)
    txt = plus.timer_day_text(U)
    check("٣ نص 25/60", "<b>25/60</b>" in txt, txt)
    check("٣ نص فاضل", "فاضل <b>35</b>" in txt, txt)

    # ---------- ٤) الهدف اتحقق
    plus.note_event(U, "study_minutes", "40")
    b = plus.timer_day_board(U)
    check("٤ خلص", b["min"] == 65 and b["pct"] == 100, b)
    check("٤ نص خلص", "خلصت هدف النهارده" in plus.timer_day_text(U), plus.timer_day_text(U))

    # ---------- ٥) دقايق الفصل
    d = plus.class_study()
    check("٥ إجمالي", d["total"] == 65, d)
    check("٥ طالب واحد", d["users"] == 1, d)
    check("٥ متوسط الطالب", d["per_user"] == 65, d)
    plus.note_event(U2, "study_minutes", "120")
    d = plus.class_study()
    check("٥ بعد التاني", d["total"] == 185 and d["users"] == 2, d)
    txt = plus.class_study_text()
    check("٥ نص", "مذاكرة الفصل" in txt, txt)
    check("٥ نص الطلاب", "<b>2</b> طالب" in txt, txt)
    check("٥ نص كويس", "المتوسط كويس" in txt, txt)

    # ---------- ٦) الأوامر متسجلة
    names = [c for h in plus.command_handlers() for c in h.commands]
    for c in ("timerday", "classstudy"):
        check("أمر %s متسجل" % c, c in names, names[-6:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
