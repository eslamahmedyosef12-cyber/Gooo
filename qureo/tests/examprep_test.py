#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examprep (تجهيز الامتحان) + /studybudget (ميزانية المراجعة) — كوريو.

    python tests/examprep_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-ep-")
os.environ["DB_PATH"] = str(Path(TMP) / "ep.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 374301


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "يوسف", "تالتة ثانوي", "معهد", "01000000003")
    db.touch_student(U, "يوسف", "يوسف")
    t = plus.today()

    # ---------- ١) مفيش امتحانات
    check("١ مفيش صفوف", plus.exam_prep_rows(U) == [], plus.exam_prep_rows(U))
    txt = plus.exam_prep_text(U)
    check("١ نص", "مفيش امتحانات" in txt, txt)
    b = plus.study_budget(U)
    check("١ ميزانية فاضية", b["total"] == 0 and b["per_day"] is None, b)
    check("١ نص الميزانية", "مفيش مستحق" in plus.study_budget_text(U), plus.study_budget_text(U))

    # ---------- ٢) امتحان ناقص البيانات
    plus.set_level_exam(U, 3, (t + dt.timedelta(days=5)).isoformat())
    rows = plus.exam_prep_rows(U)
    check("٢ صف واحد", len(rows) == 1, rows)
    r = rows[0] if rows else {}
    check("٢ الأيام", r.get("days") == 5, r)
    check("٢ نواقص ٣", sorted(r.get("missing") or []) == sorted(["الوقت", "المكان", "الهدف"]), r)
    check("٢ الحكم", r.get("verdict") in ("قريب", "محتاج شغل"), r)
    txt = plus.exam_prep_text(U)
    check("٢ نص الناقص", "ناقص:" in txt, txt)
    check("٢ نص الأمر", "/examdata" in txt, txt)

    # ---------- ٣) كمّل البيانات → البيانات كاملة
    plus.set_exam_time(U, 3, "09:00")
    plus.set_exam_place(U, 3, "قاعة 3")
    plus.set_exam_goal(U, 3, 85)
    rows = plus.exam_prep_rows(U)
    r = rows[0] if rows else {}
    check("٣ مفيش نواقص", r.get("missing") == [], r)
    txt = plus.exam_prep_text(U)
    check("٣ نص كامل", "البيانات كاملة" in txt, txt)

    # ---------- ٤) المستحق بيقلل الجاهزية
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered, seen_at) "
               "VALUES (?,?,?,?,?,?)", (U, 3, 0, 2, 0, t.isoformat()))
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered, seen_at) "
               "VALUES (?,?,?,?,?,?)", (U, 3, 1, 2, 0, t.isoformat()))
    rows = plus.exam_prep_rows(U)
    r = rows[0] if rows else {}
    check("٤ المستحق", r.get("left") == 2, r)
    txt = plus.exam_prep_text(U)
    check("٤ نص المستحق", "مستحق مراجعة" in txt, txt)

    # ---------- ٥) ميزانية المراجعة مع أيام
    b = plus.study_budget(U)
    check("٥ الإجمالي", b["total"] == 2, b)
    check("٥ الأيام", b["days"] == 5, b)
    check("٥ في اليوم", b["per_day"] == 1, b)
    check("٥ الدقايق", b["minutes"] == 2, b)
    txt = plus.study_budget_text(U)
    check("٥ نص اليوم", "حاجة/يوم" in txt, txt)
    check("٥ نص الأيام", "فاضل <b>5</b> يوم" in txt, txt)

    # ---------- ٦) امتحان قريب = ضغط أعلى
    plus.set_level_exam(U, 3, (t + dt.timedelta(days=1)).isoformat())
    b = plus.study_budget(U)
    check("٦ في اليوم", b["per_day"] == 2, b)
    check("٦ soon", b["exam_soon"] is True, b)
    check("٦ نص حاسم", "حاسم" in plus.study_budget_text(U), plus.study_budget_text(U))

    # ---------- ٧) من غير امتحان = نصيحة أسبوع
    plus.set_level_exam(U, 3, (t - dt.timedelta(days=2)).isoformat())
    b = plus.study_budget(U)
    check("٧ مفيش أيام", b["days"] is None or b["days"] < 0, b)
    txt = plus.study_budget_text(U)
    check("٧ نص أسبوع", "أسبوع" in txt or "امتحان متسجل" in txt, txt)

    # ---------- ٨) الأوامر متسجلة
    names = [c for h in plus.command_handlers() for c in h.commands]
    for c in ("examprep", "studybudget"):
        check("أمر %s متسجل" % c, c in names, names[-6:])
    h = plus.help_lines()
    for c in ("/examprep", "/studybudget"):
        check("الدليل فيه %s" % c, c in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
