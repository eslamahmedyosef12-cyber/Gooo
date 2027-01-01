#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /kitready (شنطة الامتحانات) + /parentkit (نص للأهل) — كوريو.

    python tests/kitready_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-kr-")
os.environ["DB_PATH"] = str(Path(TMP) / "kr.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 388601


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "يوسف", "تالتة ثانوي", "معهد", "01000000023")
    db.touch_student(U, "يوسف", "يوسف")
    t = plus.today()

    # ---------- ١) مفيش امتحانات
    check("١ فاضي", plus.kit_ready_rows(U) == [], plus.kit_ready_rows(U))
    check("١ نص", "مفيش امتحانات جاية" in plus.kit_ready_text(U), plus.kit_ready_text(U))
    txt = plus.parent_kit_text(U)
    check("١ نص الأهل", "مفيش امتحانات جاية" in txt, txt)

    # ---------- ٢) امتحان بشنطة ناقصة
    plus.set_level_exam(U, 2, (t + dt.timedelta(days=2)).isoformat())
    plus.set_exam_time(U, 2, "09:00")
    plus.kit_save(U, [{"t": "قلم", "done": True}, {"t": "كارنيه", "done": False}])
    rows = plus.kit_ready_rows(U)
    check("٢ صف واحد", len(rows) == 1, rows)
    check("٢ الناقص", rows and rows[0]["left"] == ["كارنيه"], rows)
    txt = plus.kit_ready_text(U)
    check("٢ نص ناقص", "ناقص: كارنيه" in txt, txt)
    check("٢ نص الأمر", "/examkit" in txt, txt)

    # ---------- ٣) شنطة كاملة
    plus.kit_save(U, [{"t": "قلم", "done": True}, {"t": "كارنيه", "done": True}])
    txt = plus.kit_ready_text(U)
    check("٣ نص كامل", "الشنطة كاملة" in txt, txt)
    check("٣ نص صباح", "/exammorning" in txt, txt)

    # ---------- ٤) نص للأهل
    plus.kit_save(U, [{"t": "قلم", "done": True}, {"t": "كارنيه", "done": False}])
    txt = plus.parent_kit_text(U)
    check("٤ العنوان", "نص للأهل عن الامتحان" in txt, txt)
    check("٤ الامتحان", "مستوى 2" in txt and "بعد 2 يوم" in txt, txt)
    check("٤ الوقت", "الساعة 09:00" in txt, txt)
    check("٤ الناقص", "كارنيه" in txt, txt)
    check("٤ النصيحة", "نوم بدري" in txt, txt)

    # ---------- ٥) امتحان عدّى مش بيظهر
    plus.set_level_exam(U, 2, (t - dt.timedelta(days=1)).isoformat())
    check("٥ فاضي تاني", plus.kit_ready_rows(U) == [], plus.kit_ready_rows(U))

    # ---------- ٦) الأوامر متسجلة
    names = [c for h in plus.command_handlers() for c in h.commands]
    for c in ("kitready", "parentkit"):
        check("أمر %s متسجل" % c, c in names, names[-6:])
    h = plus.help_lines()
    for c in ("/kitready", "/parentkit"):
        check("الدليل فيه %s" % c, c in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
