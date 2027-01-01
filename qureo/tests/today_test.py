#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /today (لوحة النهارده) — كوريو.

    python tests/today_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-td-")
os.environ["DB_PATH"] = str(Path(TMP) / "td.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 372101


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "يوسف", "تالتة ثانوي", "معهد", "01000000001")
    db.touch_student(U, "يوسف", "يوسف")
    t = plus.today()

    # ---------- ١) لوحة النهارده: طالب جديد
    d = plus.today_board(U)
    check("لوحة: التاريخ", d["date"] == t.isoformat(), d["date"])
    check("لوحة: مفيش امتحان", d["exam"] is None, d["exam"])
    txt = plus.today_text(U)
    check("لوحة: فيه العنوان", "النهارده" in txt, txt[:200])
    check("لوحة: مفيش موعد", "مفيش موعد مسجل" in txt, txt[:300])
    check("لوحة: قسم المستحق", "المستحق عليك" in txt, txt[:500])
    check("لوحة: مفيش مستحق", "مفيش حاجة مستحقة" in txt, txt[:700])
    check("لوحة: أوامر سريعة", "/mix 30" in txt and "/studyslip" in txt, txt[-200:])

    # ---------- ٢) لوحة النهارده: امتحان ومستحقات
    plus.set_level_exam(U, 3, (t + dt.timedelta(days=2)).isoformat())
    plus.set_exam_time(U, 3, "09:00")
    plus.set_exam_place(U, 3, "قاعة 3")
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
               "VALUES(?,?,?,?,?,?)", (U, 3, 4, 2, 0, t.isoformat()))
    db.mark_lesson(U, 1, 1)
    plus._exec("UPDATE lesson_progress SET seen_at=? WHERE user_id=? AND level=1 AND lesson=1",
               ((t - dt.timedelta(days=6)).isoformat(), U))
    d = plus.today_board(U)
    check("لوحة: الامتحان موجود", bool(d["exam"]), d["exam"])
    check("لوحة: فاضل يومين", d["exam"]["days"] == 2, d["exam"])
    check("لوحة: فيه الوقت", d["exam"]["time"] == "09:00", d["exam"])
    check("لوحة: فيه المكان", d["exam"]["place"] == "قاعة 3", d["exam"])
    check("لوحة: خطأ مفتوح", d["open_mistakes"] == 1, d["open_mistakes"])
    check("لوحة: درس مستحق", d["lessons_due"] >= 1, d["lessons_due"])
    txt = plus.today_text(U)
    check("لوحة: نص الامتحان", "أقرب امتحان: مستوى 3" in txt, txt[:400])
    check("لوحة: نص فاضل يومين", "فاضل 2 يوم" in txt, txt[:400])
    check("لوحة: نص الأخطاء", "أخطاء مفتوحة: <b>1</b>" in txt, txt[:700])
    check("لوحة: نص الدروس المستحقة", "دروس مستحقة المراجعة" in txt, txt[:700])

    # ---------- ٣) لوحة النهارده: امتحان النهارده
    plus.set_level_exam(U, 3, t.isoformat())
    txt = plus.today_text(U)
    check("لوحة: امتحان النهارده", "النهارده" in txt, txt[:400])

    # ---------- ٤) فحص بيانات الامتحانات
    plus.set_level_exam(U, 2, (t + dt.timedelta(days=5)).isoformat())
    txt = plus.exam_data_text(U)
    check("فحص: فيه العنوان", "فحص بيانات امتحاناتك" in txt, txt[:200])
    check("فحص: ناقص وقت ومكان", "ناقص:" in txt, txt[:400])
    check("فحص: أمر الوقت", "/examtime 2" in txt, txt[:500])
    check("فحص: أمر المكان", "/examplace 2" in txt, txt[:500])
    plus.set_exam_time(U, 2, "09:00")
    plus.set_exam_place(U, 2, "قاعة 3")
    plus.set_exam_goal(U, 2, 85)
    plus.set_exam_goal(U, 3, 85)
    txt = plus.exam_data_text(U)
    check("فحص: البيانات كاملة", "البيانات كاملة" in txt, txt[:400])
    check("فحص: مفيش ناقص", "ناقصة بيانات: <b>0</b>" in txt, txt[-300:])

    # ---------- ٥) الأمر متسجل
    cbs = [getattr(h, "callback", None) for h in plus.command_handlers()]
    check("أمر today متسجل", plus.cmd_today in cbs, "")
    check("أمر examdata متسجل", plus.cmd_examdata in cbs, "")

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
