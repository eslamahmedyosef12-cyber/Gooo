#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /srsweekly (بطاقات الأسبوع) + /exampost (بعد الامتحان) — كوريو.

    python tests/srsweekly_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-sw-")
os.environ["DB_PATH"] = str(Path(TMP) / "sw.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 382001


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "يوسف", "تالتة ثانوي", "معهد", "01000000008")
    db.touch_student(U, "يوسف", "يوسف")
    t = plus.today()

    # ---------- ١) مفيش بطاقات
    b = plus.srs_plan_board(U)
    check("١ سبعة أيام", len(b["days"]) == 7, b)
    check("١ صفر", b["total"] == 0, b)
    check("١ نص", "مفيش بطاقات مستحقة" in plus.srs_plan_text(U), plus.srs_plan_text(U))

    # ---------- ٢) توزيع على الأيام
    plus._exec("INSERT OR REPLACE INTO px_srs(user_id, level, qidx, due, reps) VALUES (?,?,?,?,?)",
               (U, 1, 0, (t - dt.timedelta(days=2)).isoformat(), 0))
    plus._exec("INSERT OR REPLACE INTO px_srs(user_id, level, qidx, due, reps) VALUES (?,?,?,?,?)",
               (U, 1, 1, (t + dt.timedelta(days=2)).isoformat(), 0))
    plus._exec("INSERT OR REPLACE INTO px_srs(user_id, level, qidx, due, reps) VALUES (?,?,?,?,?)",
               (U, 1, 2, (t + dt.timedelta(days=20)).isoformat(), 0))
    b = plus.srs_plan_board(U)
    check("٢ النهارده", b["days"][0]["n"] == 1, b)
    check("٢ فايت", b["late"] == 1, b)
    check("٢ بعد يومين", b["days"][2]["n"] == 1, b)
    check("٢ الإجمالي", b["total"] == 2, b)
    txt = plus.srs_plan_text(U)
    check("٢ نص", "الإجمالي: <b>2</b>" in txt, txt)
    check("٢ نص فايت", "فاتت موعدها" in txt, txt)

    # ---------- ٣) بعد الامتحان: مفيش امتحانات عدّت
    check("٣ فاضي", plus.exam_post_steps(U) == [], plus.exam_post_steps(U))
    check("٣ نص", "مفيش امتحانات عدّت" in plus.exam_post_text(U), plus.exam_post_text(U))

    # ---------- ٤) امتحان عدّى من غير درجة
    plus.set_level_exam(U, 2, (t - dt.timedelta(days=3)).isoformat())
    plus.set_exam_goal(U, 2, 80)
    rows = plus.exam_post_steps(U)
    check("٤ صف واحد", len(rows) == 1, rows)
    check("٤ مش مسجل", rows and rows[0]["recorded"] is False, rows)
    txt = plus.exam_post_text(U)
    check("٤ نص سجّل", "/realexam 2" in txt, txt)

    # ---------- ٥) درجة مسجلة فوق الهدف
    plus._exec("INSERT OR REPLACE INTO px_realexam(user_id, level, score, total, ts) "
               "VALUES (?,?,?,?,?)", (U, 2, 18, 20, t.isoformat() + " 12:00:00"))
    rows = plus.exam_post_steps(U)
    r = rows[0] if rows else {}
    check("٥ مسجل", r.get("recorded") is True, r)
    check("٥ النسبة", r.get("pct") == 90, r)
    check("٥ الهدف", r.get("goal") == 80, r)
    txt = plus.exam_post_text(U)
    check("٥ نص فوق", "فوق هدفك" in txt, txt)
    check("٥ نص الخطوة", "/mistakenote" in txt, txt)

    # ---------- ٦) امتحان جاي مش بيتحسب
    plus.set_level_exam(U, 3, (t + dt.timedelta(days=5)).isoformat())
    rows = plus.exam_post_steps(U)
    check("٦ لسه صف واحد", len(rows) == 1 and rows[0]["lv"] == 2, rows)

    # ---------- ٧) الأوامر متسجلة
    names = [c for h in plus.command_handlers() for c in h.commands]
    for c in ("srsweekly", "exampost"):
        check("أمر %s متسجل" % c, c in names, names[-6:])
    h = plus.help_lines()
    for c in ("/srsweekly", "/exampost"):
        check("الدليل فيه %s" % c, c in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
