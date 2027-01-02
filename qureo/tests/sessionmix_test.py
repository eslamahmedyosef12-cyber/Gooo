#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /sessionmix (توزيع الجلسات) + /notesmix (ملاحظاتك بالمستوى) — كوريو.

    python tests/sessionmix_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-sm-")
os.environ["DB_PATH"] = str(Path(TMP) / "sm.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 395511


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "يوسف", "تالتة ثانوي", "معهد", "01000000051")
    db.touch_student(U, "يوسف", "يوسف")
    t = plus.today()

    # ---------- ١) مفيش جلسات
    b = plus.session_mix(U)
    check("١ صفر", b["n"] == 0 and b["total"] == 0, b)
    txt = plus.session_mix_text(U)
    check("١ نص", "مفيش جلسات مسجلة" in txt, txt)

    # ---------- ٢) جلسات مختلفة الأطوال
    for m in (10, 20, 45, 90):
        plus.note_event(U, "study_minutes", str(m))
    b = plus.session_mix(U)
    check("٢ العدد", b["n"] == 4, b)
    check("٢ الإجمالي", b["total"] == 165, b)
    check("٢ المتوسط", b["avg"] == 41, b)
    check("٢ الأطول", b["longest"] == 90, b)
    check("٢ الأقصر", b["shortest"] == 10, b)
    check("٢ قصيرة", b["buckets"]["short"] == 1, b)
    check("٢ متوسطة", b["buckets"]["mid"] == 1, b)
    check("٢ طويلة", b["buckets"]["long"] == 1, b)
    check("٢ أطول من ساعة", b["buckets"]["xlong"] == 1, b)
    txt = plus.session_mix_text(U)
    check("٢ نص العدد", "<b>4</b> جلسة" in txt, txt)
    check("٢ نص التوزيع", "أقل من ١٥ دقيقة" in txt, txt)

    # ---------- ٣) جلسات قصيرة كتير
    for _ in range(6):
        plus.note_event(U, "study_minutes", "5")
    txt = plus.session_mix_text(U)
    check("٣ نص قصيرة", "معظم جلساتك قصيرة" in txt, txt)

    # ---------- ٤) جلسة بره النافذة
    b = plus.session_mix(U, 1)
    check("٤ بره النافذة", b["n"] <= 10, b)

    # ---------- ٥) ملاحظات: مفيش
    check("٥ فاضي", plus.notes_mix_rows(U) == [], plus.notes_mix_rows(U))
    txt = plus.notes_mix_text(U)
    check("٥ نص", "مفيش ملاحظات لسه" in txt, txt)

    # ---------- ٦) ملاحظات دروس
    plus.set_lesson_note(U, 1, 1, "راجع المثال التاني")
    plus.set_lesson_note(U, 1, 2, "الفرق بين الحالتين")
    plus.set_lesson_note(U, 2, 1, "تعريف مهم")
    rows = plus.notes_mix_rows(U)
    check("٦ مستويين", len(rows) == 2, rows)
    check("٦ الأول الأكتر", rows[0]["lv"] == 1 and rows[0]["lesson"] == 2, rows)
    check("٦ التمرين صفر", rows[0]["ex"] == 0, rows)
    check("٦ الإجمالي", rows[0]["total"] == 2, rows)
    txt = plus.notes_mix_text(U)
    check("٦ نص", "ملاحظة درس" in txt, txt)

    # ---------- ٧) ملاحظة تمرين
    plus._ensure_ex_notes()
    plus._exec("INSERT OR REPLACE INTO px_ex_notes(user_id, level, lesson, ex_index, note) "
               "VALUES (?,?,?,?,?)", (U, 1, 1, 1, "غلطت في الخطوة ٢"))
    rows = plus.notes_mix_rows(U)
    lv1 = [r for r in rows if r["lv"] == 1][0]
    check("٧ تمرين واحد", lv1["ex"] == 1, rows)
    check("٧ الإجمالي", lv1["total"] == 3, rows)

    # ---------- ٨) الأوامر متسجلة
    names = [c for h in plus.command_handlers() for c in h.commands]
    for c in ("sessionmix", "notesmix"):
        check("أمر %s متسجل" % c, c in names, names[-6:])
    h = plus.help_lines()
    for c in ("/sessionmix", "/notesmix"):
        check("الدليل فيه %s" % c, c in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
