#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /lessonorder (ترتيب شغلك) + /parentmix (نص واحد للأهل) — كوريو.

    python tests/lessonorder_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-lo-")
os.environ["DB_PATH"] = str(Path(TMP) / "lo.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 395411


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "يوسف", "تالتة ثانوي", "معهد", "01000000050")
    db.touch_student(U, "يوسف", "يوسف")
    t = plus.today()

    # ---------- ١) مفيش حاجة
    check("١ فاضي", plus.lesson_order_rows(U) == [], plus.lesson_order_rows(U))
    txt = plus.lesson_order_text(U)
    check("١ نص", "مفيش حاجة مستحقة" in txt, txt)

    # ---------- ٢) مراجعة مستحقة الأول
    db.mark_lesson(U, 1, 1)
    plus._exec("UPDATE lesson_progress SET seen_at=? WHERE user_id=? AND level=1 AND lesson=1",
               ((t - dt.timedelta(days=8)).isoformat(), U))
    rows = plus.lesson_order_rows(U)
    check("٢ فيه صف", len(rows) >= 1, rows)
    check("٢ الأول مراجعة", "مراجعة مستحقة" in rows[0]["why"], rows)
    check("٢ أمر المراجعة", rows[0]["cmd"].startswith("/lessonreview"), rows)
    txt = plus.lesson_order_text(U)
    check("٢ نص", "ترتيب شغلك" in txt, txt)

    # ---------- ٣) أخطاء بعد المراجعة
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered, seen_at) "
               "VALUES (?,?,?,?,?,?)", (U, 2, 0, 2, 0, t.isoformat()))
    rows = plus.lesson_order_rows(U)
    whys = [r["why"] for r in rows]
    check("٣ فيه أخطاء", any("خطأ مفتوح" in w for w in whys), whys)
    check("٣ المراجعة الأول", "مراجعة مستحقة" in rows[0]["why"], rows)

    # ---------- ٤) درس من غير ملاحظة في الآخر
    db.mark_lesson(U, 1, 2)
    rows = plus.lesson_order_rows(U)
    check("٤ فيه ملاحظة ناقصة", any("من غير ملاحظة" in r["why"] for r in rows),
          [r["why"] for r in rows])
    check("٤ الأخير ملاحظة", "من غير ملاحظة" in rows[-1]["why"], rows)

    # ---------- ٥) الحد الأقصى
    rows = plus.lesson_order_rows(U, 2)
    check("٥ حد أقصى", len(rows) <= 2, rows)

    # ---------- ٦) نص الأهل: مفيش بيانات
    txt = plus.parent_mix_text(U)
    check("٦ نص فاضي", "لسه مفيش بيانات كفاية" in txt, txt)
    check("٦ أمر", "/timer start" in txt, txt)

    # ---------- ٧) نص الأهل بمذاكرة
    plus.note_event(U, "study_minutes", "90")
    txt = plus.parent_mix_text(U)
    check("٧ نص المذاكرة", "المذاكرة:" in txt, txt)
    check("٧ نص الانسخ", "انسخ ده وابعته" in txt, txt)

    # ---------- ٨) نص الأهل بحضور وامتحان
    plus._ensure_attend()
    plus._exec("INSERT OR REPLACE INTO px_attend(user_id, session) VALUES (?,?)",
               (U, "2027-01-02 10:00"))
    plus._exec("INSERT OR REPLACE INTO px_realexam(user_id, level, score, total, ts) "
               "VALUES (?,?,?,?,?)", (U, 2, 17, 20, "2027-01-02 10:00:00"))
    txt = plus.parent_mix_text(U)
    check("٨ نص الحضور", "الحضور:" in txt, txt)
    check("٨ نص الامتحان", "آخر امتحان مستوى 2: 85%" in txt, txt)

    # ---------- ٩) الأوامر متسجلة
    names = [c for h in plus.command_handlers() for c in h.commands]
    for c in ("lessonorder", "parentmix"):
        check("أمر %s متسجل" % c, c in names, names[-6:])
    h = plus.help_lines()
    for c in ("/lessonorder", "/parentmix"):
        check("الدليل فيه %s" % c, c in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
