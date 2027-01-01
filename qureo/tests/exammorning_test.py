#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /exammorning (صباح الامتحان) + /examnight (ليلة الامتحان) — كوريو.

    python tests/exammorning_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-em-")
os.environ["DB_PATH"] = str(Path(TMP) / "em.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 387501


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "يوسف", "تالتة ثانوي", "معهد", "01000000022")
    db.touch_student(U, "يوسف", "يوسف")
    t = plus.today()

    # ---------- ١) مفيش امتحانات
    b = plus.exam_morning_board(U)
    check("١ صباح فاضي", b["exam"] is None, b)
    check("١ نص", "مفيش امتحان النهارده" in plus.exam_morning_text(U), plus.exam_morning_text(U))
    n = plus.exam_night_board(U)
    check("١ ليلة فاضية", n["exam"] is None, n)
    check("١ نص ليلة", "مفيش امتحان بكرة" in plus.exam_night_text(U), plus.exam_night_text(U))

    # ---------- ٢) امتحان بعد ٥ أيام (مش النهارده)
    plus.set_level_exam(U, 2, (t + dt.timedelta(days=5)).isoformat())
    b = plus.exam_morning_board(U)
    check("٢ مش النهارده", b["exam"] is None, b)
    txt = plus.exam_morning_text(U)
    check("٢ نص أقرب", "أقرب امتحان: مستوى <b>2</b>" in txt, txt)

    # ---------- ٣) امتحان النهارده من غير بيانات
    plus.set_level_exam(U, 2, t.isoformat())
    b = plus.exam_morning_board(U)
    check("٣ النهارده", b["exam"] and b["exam"]["lv"] == 2, b)
    check("٣ مش جاهز", b["ready"] is False, b)
    txt = plus.exam_morning_text(U)
    check("٣ نص الوقت ناقص", "/examtime 2" in txt, txt)
    check("٣ نص المكان ناقص", "/examplace 2" in txt, txt)

    # ---------- ٤) امتحان النهارده بكل البيانات
    plus.set_exam_time(U, 2, "09:00")
    plus.set_exam_place(U, 2, "قاعة 5")
    plus.kit_save(U, [{"t": "قلم", "done": True}])
    b = plus.exam_morning_board(U)
    check("٤ جاهز", b["ready"] is True, b)
    check("٤ الوقت", b["time"] == "09:00", b)
    check("٤ الشنطة", b["kit_left"] == [], b)
    txt = plus.exam_morning_text(U)
    check("٤ نص جاهز", "الشنطة كاملة" in txt, txt)
    check("٤ نص المكان", "قاعة 5" in txt, txt)

    # ---------- ٥) شنطة ناقصة
    plus.kit_save(U, [{"t": "قلم", "done": True}, {"t": "كارنيه", "done": False}])
    b = plus.exam_morning_board(U)
    check("٥ ناقص", b["kit_left"] == ["كارنيه"] and b["ready"] is False, b)
    check("٥ نص ناقص", "الشنطة ناقصة" in plus.exam_morning_text(U), plus.exam_morning_text(U))

    # ---------- ٦) ليلة الامتحان
    plus.set_level_exam(U, 2, (t - dt.timedelta(days=1)).isoformat())
    plus.set_level_exam(U, 3, (t + dt.timedelta(days=1)).isoformat())
    n = plus.exam_night_board(U)
    check("٦ بكرة", n["exam"] and n["exam"]["lv"] == 3, n)
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered, seen_at) "
               "VALUES (?,?,?,?,?,?)", (U, 3, 0, 1, 0, t.isoformat()))
    n = plus.exam_night_board(U)
    check("٦ مراجعة خفيفة", n["light"] == 1, n)
    txt = plus.exam_night_text(U)
    check("٦ نص بكرة", "بكرة" in txt, txt)
    check("٦ نص النوم", "نام بدري" in txt, txt)

    # ---------- ٧) الأوامر متسجلة
    names = [c for h in plus.command_handlers() for c in h.commands]
    for c in ("exammorning", "examnight"):
        check("أمر %s متسجل" % c, c in names, names[-6:])
    h = plus.help_lines()
    for c in ("/exammorning", "/examnight"):
        check("الدليل فيه %s" % c, c in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
