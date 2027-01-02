#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /timerfile (ملف الدقايق) + /classstudyfile (ملف دقايق الفصل) — كوريو.

    python tests/timerfile_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-tf-")
os.environ["DB_PATH"] = str(Path(TMP) / "tf.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 393001
U2 = 393002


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
        db.register_user(uid, nm, "تالتة ثانوي", "معهد", "0100000003%d" % (uid % 10))
        db.touch_student(uid, nm, nm)

    # ---------- ١) ملف فاضي
    path, name = plus.timer_file(U)
    check("١ الملف", bool(path), (path, name))
    check("١ الاسم", name == "study-minutes.txt", name)
    body = Path(path).read_text(encoding="utf-8") if path else ""
    check("١ العنوان", "سجل دقايق المذاكرة" in body, body[:80])
    check("١ الإجمالي", "الإجمالي: 0 دقيقة" in body, body)

    # ---------- ٢) ملف بدقايق
    plus.note_event(U, "study_minutes", "40")
    plus.set_timer_goal(U, 60)
    path, name = plus.timer_file(U, days=7)
    body = Path(path).read_text(encoding="utf-8") if path else ""
    check("٢ الإجمالي", "الإجمالي: 40 دقيقة" in body, body)
    check("٢ المتوسط", "المتوسط اليومي" in body, body)
    check("٢ أحسن يوم", "أحسن يوم" in body, body)
    check("٢ الهدف", "هدفك اليومي: 60 دقيقة" in body, body)

    # ---------- ٣) ملف الفصل
    plus.note_event(U2, "study_minutes", "80")
    path2, name2 = plus.class_study_file(days=7)
    check("٣ الملف", bool(path2), (path2, name2))
    check("٣ الاسم", name2 == "class-minutes.txt", name2)
    body2 = Path(path2).read_text(encoding="utf-8") if path2 else ""
    check("٣ العنوان", "دقايق مذاكرة الفصل" in body2, body2[:80])
    check("٣ الإجمالي", "الإجمالي: 120 دقيقة" in body2, body2)
    check("٣ طالبين", "(2 طالب)" in body2, body2)

    # ---------- ٤) الأوامر متسجلة
    names = [c for h in plus.command_handlers() for c in h.commands]
    for c in ("timerfile", "classstudyfile"):
        check("أمر %s متسجل" % c, c in names, names[-6:])
    h = plus.help_lines()
    check("الدليل فيه timerfile", "/timerfile" in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
