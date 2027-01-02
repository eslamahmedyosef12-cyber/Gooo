#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examfit (يكفي قبل الامتحان؟) + /timeplan (توزيع وقت النهارده) — كوريو.

    python tests/examfit_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-ef-")
os.environ["DB_PATH"] = str(Path(TMP) / "ef.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 394711


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "يوسف", "تالتة ثانوي", "معهد", "01000000043")
    db.touch_student(U, "يوسف", "يوسف")
    t = plus.today()

    # ---------- ١) مفيش حاجة مستحقة
    f = plus.exam_fit(U)
    check("١ صفر", f["units"] == 0, f)
    check("١ يكفي", f["fits"] is True, f)
    txt = plus.exam_fit_text(U)
    check("١ نص", "مفيش حاجة مستحقة" in txt, txt)

    # ---------- ٢) أخطاء وبطاقات من غير امتحان
    for q in range(4):
        plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered, seen_at) "
                   "VALUES (?,?,?,?,?,?)", (U, 1, q, 1, 0, t.isoformat()))
    plus._exec("INSERT OR REPLACE INTO px_srs(user_id, level, qidx, due, reps) "
               "VALUES (?,?,?,?,?)", (U, 1, 0, t.isoformat(), 1))
    f = plus.exam_fit(U)
    check("٢ وحدات", f["units"] == 5, f)
    check("٢ أخطاء", f["mistakes"] == 4, f)
    check("٢ بطاقات", f["cards"] == 1, f)
    check("٢ مفيش أيام", f["days"] is None, f)
    txt = plus.exam_fit_text(U)
    check("٢ نص التفصيل", "أخطاء مفتوحة: <b>4</b>" in txt, txt)
    check("٢ نص مفيش امتحان", "مفيش امتحان متسجل" in txt, txt)

    # ---------- ٣) امتحان قريب والوقت مش كافي
    plus.set_exam_date(U, (t + dt.timedelta(days=1)).isoformat())
    plus.set_timer_goal(U, 30)
    f = plus.exam_fit(U)
    check("٣ يوم واحد", f["days"] == 1, f)
    check("٣ في اليوم", f["per_day"] == 5, f)
    check("٣ الدقايق", f["need_min"] == 20, f)
    check("٣ الهدف", f["daily_goal"] == 30, f)
    check("٣ بيدخل", f["fits"] is True, f)
    plus.set_timer_goal(U, 15)
    f = plus.exam_fit(U)
    check("٣ مش بيدخل", f["fits"] is False, f)
    txt = plus.exam_fit_text(U)
    check("٣ نص زيادة", "زيادة في اليوم" in txt, txt)

    # ---------- ٤) امتحان النهارده
    plus.set_exam_date(U, t.isoformat())
    txt = plus.exam_fit_text(U)
    check("٤ النهارده", "امتحانك النهارده" in txt, txt)

    # ---------- ٥) توزيع الوقت: مفيش هدف ولا سجل
    plus.set_timer_goal(U, 0)
    p = plus.time_plan_blocks(U)
    check("٥ الهدف الافتراضي", p["goal"] == 60, p)
    check("٥ فيه بلوكات", len(p["blocks"]) >= 1, p)
    check("٥ مش أكتر من ٣", len(p["blocks"]) <= 3, p)
    total = sum(b["m"] for b in p["blocks"])
    check("٥ الدقايق في الحدود", 10 <= total <= p["left"], (total, p["left"]))
    txt = plus.time_plan_text(U)
    check("٥ نص", "توزيع وقت النهارده" in txt, txt)
    check("٥ نص تايمر", "/timer start" in txt, txt)

    # ---------- ٦) سجل مذاكرة النهارده
    plus.note_event(U, "study_minutes", "20")
    p = plus.time_plan_blocks(U)
    check("٦ سجلت", p["done"] == 20, p)
    check("٦ فاضل", p["left"] == 40, p)
    total = sum(b["m"] for b in p["blocks"])
    check("٦ البلوكات من الفاضل", total <= 40, (total, p["left"]))

    # ---------- ٧) الهدف اكتمل
    plus.set_timer_goal(U, 20)
    p = plus.time_plan_blocks(U)
    check("٧ فاضل صفر", p["left"] == 0, p)
    check("٧ مفيش بلوكات", p["blocks"] == [], p)
    txt = plus.time_plan_text(U)
    check("٧ نص اكتمل", "اكتمل" in txt, txt)

    # ---------- ٨) الأوامر متسجلة
    names = [c for h in plus.command_handlers() for c in h.commands]
    for c in ("examfit", "timeplan"):
        check("أمر %s متسجل" % c, c in names, names[-6:])
    h = plus.help_lines()
    for c in ("/examfit", "/timeplan"):
        check("الدليل فيه %s" % c, c in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
