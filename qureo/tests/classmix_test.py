#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /classmix (توزيع نقاط الفصل) + /attendgap (حصص غبتها) — كوريو.

    python tests/classmix_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-cmx-")
os.environ["DB_PATH"] = str(Path(TMP) / "cmx.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 395811
U2 = 395812
U3 = 395813
U4 = 395814


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    for uid, nm in ((U, "يوسف"), (U2, "سارة"), (U3, "أحمد"), (U4, "منى")):
        db.register_user(uid, nm, "تالتة ثانوي", "معهد", "01000000054")
        db.touch_student(uid, nm, nm)
    t = plus.today()

    # ---------- ١) مفيش نقاط
    b = plus.class_mix()
    check("١ صفر", b["players"] == 0, b)
    txt = plus.class_mix_text(U)
    check("١ نص", "محدش خد نقاط" in txt, txt)

    # ---------- ٢) توزيع على فئات
    plus.note_event(U2, "xp", "150")
    plus.note_event(U3, "xp", "70")
    plus.note_event(U4, "xp", "20")
    plus.note_event(U, "xp", "40")
    b = plus.class_mix()
    check("٢ مشاركين", b["players"] == 4, b)
    check("٢ الإجمالي", b["total"] == 280, b)
    check("٢ الأعلى", b["best"] == 150, b)
    check("٢ فئة عليا", b["buckets"]["top"] == 1, b)
    check("٢ فئة وسطى", b["buckets"]["mid"] == 1, b)
    check("٢ فئة واطية", b["buckets"]["low"] == 2, b)
    txt = plus.class_mix_text(U)
    check("٢ نص", "توزيع نقاط الفصل" in txt, txt)
    check("٢ نص الفئات", "١٠٠ XP أو أكتر" in txt, txt)
    check("٢ نص نقاطي", "نقاطك: <b>40 XP</b>" in txt, txt)
    check("٢ نص الفاضل", "فاضل <b>10 XP</b>" in txt, txt)

    # ---------- ٣) من غير نقاط
    txt = plus.class_mix_text(395899)
    check("٣ نص صفر", "لسه من غير نقاط" in txt, txt)

    # ---------- ٤) مسجلين من غير نقاط
    db.register_user(395815, "خالد", "تالتة ثانوي", "معهد", "01000000055")
    b = plus.class_mix()
    check("٤ فيه صفر", b["buckets"]["zero"] >= 1, b)

    # ---------- ٥) حصص: مفيش
    check("٥ فاضي", plus.attend_gap(U) == [], plus.attend_gap(U))
    txt = plus.attend_gap_text(U)
    check("٥ نص", "مفيش حصة مسجلة غبتها" in txt, txt)

    # ---------- ٦) حصتين وأنا في واحدة
    plus._ensure_attend()
    plus._exec("INSERT OR REPLACE INTO px_attend(user_id, session) VALUES (?,?)",
               (U, "2027-01-01 10:00"))
    plus._exec("INSERT OR REPLACE INTO px_attend(user_id, session) VALUES (?,?)",
               (U2, "2027-01-02 10:00"))
    rows = plus.attend_gap(U)
    check("٦ واحدة", len(rows) == 1, rows)
    check("٦ اليوم", rows[0]["day"] == "2027-01-02", rows)
    txt = plus.attend_gap_text(U)
    check("٦ نص", "حصة مسجلة وانت مش فيها" in txt, txt)
    check("٦ نص التاريخ", "2027-01-02" in txt, txt)

    # ---------- ٧) حضرت الاتنين
    plus._exec("INSERT OR REPLACE INTO px_attend(user_id, session) VALUES (?,?)",
               (U, "2027-01-02 10:00"))
    check("٧ فاضي", plus.attend_gap(U) == [], plus.attend_gap(U))

    # ---------- ٨) الأوامر متسجلة
    names = [c for h in plus.command_handlers() for c in h.commands]
    for c in ("classmix", "attendgap"):
        check("أمر %s متسجل" % c, c in names, names[-6:])
    h = plus.help_lines()
    for c in ("/classmix", "/attendgap"):
        check("الدليل فيه %s" % c, c in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
