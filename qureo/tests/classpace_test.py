#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /classpace (إيقاع نقاط الفصل) + /studygoal (دقايقك مقابل هدفك) — كوريو.

    python tests/classpace_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-cp-")
os.environ["DB_PATH"] = str(Path(TMP) / "cp.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 396211
U2 = 396212


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def iso_week(d):
    i = d.isocalendar()
    return "%04d-W%02d" % (i[0], i[1])


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "يوسف", "تالتة ثانوي", "معهد", "01000000059")
    db.touch_student(U, "يوسف", "يوسف")
    db.register_user(U2, "سارة", "تالتة ثانوي", "معهد", "01000000060")
    db.touch_student(U2, "سارة", "سارة")
    t = plus.today()

    # ---------- ١) مفيش نقاط
    rows = plus.class_pace_weeks(4)
    check("١ فاضي", rows == [], rows)
    txt = plus.class_pace_text(4)
    check("١ العنوان", "إيقاع الفصل" in txt, txt[:80])
    check("١ مفيش", "مفيش نقاط" in txt, txt)

    # ---------- ٢) أسابيع مختلفة
    d_this = t
    d_last = t - dt.timedelta(days=7)
    for uid, day, xp in ((U, d_this, 20), (U2, d_this, 30), (U, d_last, 10)):
        plus._exec("INSERT INTO px_events(user_id, kind, data, ts) VALUES (?,?,?,?)",
                   (uid, "xp", "quiz:%d" % xp, day.isoformat() + " 12:00:00"))
    rows = plus.class_pace_weeks(4)
    check("٢ أسبوعين", len(rows) == 2, rows)
    check("٢ ترتيب", rows[0]["w"] <= rows[-1]["w"], rows)
    check("٢ إجمالي القديم", rows[0]["total"] == 10, rows)
    check("٢ إجمالي الجديد", rows[-1]["total"] == 50, rows)
    check("٢ مشاركين", rows[-1]["players"] == 2, rows)
    check("٢ مشارك واحد", rows[0]["players"] == 1, rows)
    check("٢ مفاتيح", rows[-1]["w"] == iso_week(d_this), rows)

    txt = plus.class_pace_text(4)
    check("٢ الرقم", "50" in txt, txt)
    check("٢ الطلبة", "2 طالب" in txt, txt)
    check("٢ نسبة", "%" in txt, txt)
    check("٢ أقوى", "أقوى أسبوع" in txt, txt)

    # ---------- ٣) هدف الدقايق — مفيش هدف
    b = plus.study_goal_fit(U)
    check("٣ هدف افتراضي", b["goal"] == 60, b)
    check("٣ صفر دقايق", b["total"] == 0, b)
    check("٣ مستهدف", b["target"] == 60 * b["days_gone"], b)
    check("٣ نسبة", b["pct"] == 0, b)
    txt = plus.study_goal_text(U)
    check("٣ العنوان", "هدف دقايقك" in txt, txt[:80])
    check("٣ متأخر", "متأخر" in txt or "فاضل" in txt, txt)

    # ---------- ٤) هدف محدد + دقايق مسجلة
    ok, _msg = plus.set_timer_goal(U, 45)
    check("٤ الهدف اتحدد", ok, _msg)
    plus.note_event(U, "study_minutes", "30")
    plus.note_event(U, "study_minutes", "25")
    b = plus.study_goal_fit(U)
    check("٤ الهدف", b["goal"] == 45, b)
    check("٤ الدقايق", b["total"] == 55, b)
    check("٤ المستهدف", b["target"] == 45 * b["days_gone"], b)
    txt = plus.study_goal_text(U)
    check("٤ الرقم", "55" in txt, txt)
    check("٤ الفوق", ("فوق الهدف" in txt) or ("قريب من الهدف" in txt)
          or ("متأخر" in txt), txt)
    check("٤ شريط", "█" in txt or "░" in txt, txt)

    # ---------- ٥) الأوامر متسجلة
    cmds = set()
    for h in plus.command_handlers():
        cmds.update(h.commands)
    check("٥ classpace", "classpace" in cmds, sorted(c for c in cmds if "class" in c))
    check("٥ studygoal", "studygoal" in cmds, sorted(c for c in cmds if "study" in c))
    check("٥ المية القديمة", "quizheat" in cmds, "")

    print()
    if FAILS:
        print("فشل %d" % len(FAILS))
        return 1
    print("كله تمام ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
