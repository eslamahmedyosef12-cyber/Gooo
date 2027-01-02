#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examready (جاهز للامتحان؟) + /parentreport (تقرير الأهل) — كوريو.

    python tests/examready_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-er-")
os.environ["DB_PATH"] = str(Path(TMP) / "er.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 396311
U2 = 396312


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "يوسف", "تالتة ثانوي", "معهد", "01000000061")
    db.touch_student(U, "يوسف", "يوسف")
    t = plus.today()

    # ---------- ١) حساب جديد — مفيش بيانات
    b = plus.exam_ready(U)
    check("١ مستحق صفر", b["due"] == 0, b)
    check("١ غلطات صفر", b["weak"] == 0, b)
    check("١ دقة", b["acc"] is None, b)
    check("١ درجة", 0 <= b["score"] <= 100, b)
    check("١ حكم", b["verdict"] in ("جاهز", "قريب", "مش جاهز"), b)
    txt = plus.exam_ready_text(U)
    check("١ العنوان", "جاهز للامتحان" in txt, txt[:80])
    check("١ مفيش ديون", "مفيش حاجة مستحقة" in txt, txt)

    # ---------- ٢) ديون مراجعة وغلطات
    for i in range(5):
        plus._exec("INSERT OR REPLACE INTO px_srs(user_id, level, qidx, due, reps) "
                   "VALUES (?,?,?,?,?)", (U, 1, i, t.isoformat(), 2))
    for i in range(3):
        plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered, seen_at) "
                   "VALUES (?,?,?,?,?,?)", (U, 1, i, 2, 0, t.isoformat()))
    b2 = plus.exam_ready(U)
    check("٢ مستحق", b2["due"] == 5, b2)
    check("٢ غلطات", b2["weak"] == 3, b2)
    check("٢ الدرجة نزلت", b2["score"] < b["score"], (b, b2))
    txt = plus.exam_ready_text(U)
    check("٢ المستحق في النص", "5" in txt, txt)
    check("٢ الغلطات في النص", "3" in txt, txt)

    # ---------- ٣) دقة تمارين
    for i in range(8):
        plus._exec("INSERT INTO quiz_answers(user_id, level, qidx, correct, answered_at) "
                   "VALUES (?,?,?,?,?)", (U, 1, i, 1 if i < 6 else 0, t.isoformat()))
    b3 = plus.exam_ready(U)
    check("٣ الدقة", b3["acc"] is not None and abs(b3["acc"] - 75.0) < 0.01, b3)
    check("٣ عدد الأسئلة", b3["answers"] == 8, b3)
    txt = plus.exam_ready_text(U)
    check("٣ الدقة في النص", "75%" in txt, txt)

    # ---------- ٤) امتحان حقيقي
    plus._exec("INSERT OR REPLACE INTO px_realexam(user_id, level, score, total, ts) "
               "VALUES (?,?,?,?,?)", (U, 2, 18, 20, t.isoformat() + " 10:00:00"))
    b4 = plus.exam_ready(U)
    check("٤ عدد الامتحانات", b4["exams"] == 1, b4)
    check("٤ نسبة الامتحان", abs(b4["exam_pct"] - 90.0) < 0.01, b4)
    txt = plus.exam_ready_text(U)
    check("٤ الامتحان في النص", "90%" in txt, txt)

    # ---------- ٥) تقرير الأهل — مفيش نشاط (حساب تاني)
    db.register_user(U2, "سارة", "تالتة ثانوي", "معهد", "01000000062")
    db.touch_student(U2, "سارة", "سارة")
    rep = plus.parent_week_report(U2)
    check("٥ من", rep["from"] == plus.week_start().isoformat(), rep)
    check("٥ الاسم", rep["name"] == "سارة", rep)
    txt = plus.parent_week_text(U2)
    check("٥ العنوان", "تقرير الأسبوع" in txt, txt[:80])
    check("٥ مفيش", "مفيش نشاط" in txt, txt)
    check("٥ اسمي", "يوسف" not in txt, txt)

    # ---------- ٦) تقرير الأهل بأرقام
    plus.note_event(U, "study_minutes", "40")
    plus.note_event(U, "study_minutes", "35")
    plus.note_event(U, "xp", "quiz:12")
    db.mark_lesson(U, 1, 1)
    db.mark_lesson(U, 1, 2)
    rep = plus.parent_week_report(U)
    check("٦ الاسم", rep["name"] == "يوسف", rep)
    check("٦ الدقايق", rep["minutes"] == 75, rep)
    check("٦ النقاط", rep["xp"] == 12, rep)
    check("٦ الدروس", rep["lessons"] == 2, rep)
    check("٦ أيام", rep["active"] == 1, rep)
    check("٦ امتحانات", len(rep["exams"]) == 1, rep)
    txt = plus.parent_week_text(U)
    check("٦ ساعة", "ساعة" in txt, txt)
    check("٦ الدقايق نص", "15" in txt, txt)
    check("٦ الدروس نص", "2" in txt, txt)
    check("٦ الامتحان نص", "مستوى" in txt, txt)

    # ---------- ٧) الأوامر متسجلة
    cmds = set()
    for h in plus.command_handlers():
        cmds.update(h.commands)
    check("٧ examready", "examready" in cmds, "")
    check("٧ parentreport", "parentreport" in cmds, "")
    check("٧ القديم", "classpace" in cmds, "")

    print()
    if FAILS:
        print("فشل %d" % len(FAILS))
        return 1
    print("كله تمام ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
