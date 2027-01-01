#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /studyslip (ورقة مذاكرة اليوم) + /classexamslip (كشف امتحانات الفصل) — كوريو.

    python tests/studyslip_classexamslip_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-ssl-")
os.environ["DB_PATH"] = str(Path(TMP) / "ssl.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 371301
U2 = 371302


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((U, "يوسف"), (U2, "سارة")):
        db.register_user(uid, name, "تالتة ثانوي", "معهد", "01000000001")
        db.touch_student(uid, name, name)
    t = plus.today()

    # ---------- ١) ورقة مذاكرة: طالب جديد
    path, info = plus.study_slip_file(U)
    check("ورقة: اتجهّزت", bool(path), info)
    check("ورقة: اسم الملف", info == "study-slip.txt", info)
    body = Path(path).read_text(encoding="utf-8")
    check("ورقة: فيه العنوان", "ورقة مذاكرة اليوم" in body, body[:200])
    check("ورقة: فيه التاريخ", t.isoformat() in body, body[:200])
    check("ورقة: مفيش امتحان", "مفيش موعد مسجل" in body, body[:400])
    check("ورقة: قسم الدروس", "دروس مستحقة المراجعة" in body, body[:400])
    check("ورقة: مفيش دروس", "مفيش دروس مستحقة" in body, body[:500])
    check("ورقة: البطاقات", "بطاقات مراجعة مستحقة: 0" in body, body[:600])
    check("ورقة: التمارين", "تمارين علّمت عليها مراجعة" in body, body[:700])
    check("ورقة: الأخطاء", "أخطاء مفتوحة: 0" in body, body[:800])

    # ---------- ١ب) كشف امتحانات الفصل: مفيش امتحانات
    path, info = plus.class_exams_slip(21)
    check("كشف: مفيش امتحانات", path is None, info)
    check("كشف: الرسالة", "مفيش امتحانات فصل" in info, info)

    # ---------- ٢) ورقة مذاكرة: بيانات
    db.mark_lesson(U, 3, 1)
    plus._exec("UPDATE lesson_progress SET seen_at=? WHERE user_id=? AND level=3 AND lesson=1",
               ((t - dt.timedelta(days=6)).isoformat(), U))
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
               "VALUES(?,?,?,?,?,?)", (U, 3, 4, 3, 0, t.isoformat()))
    plus.set_level_exam(U, 3, (t + dt.timedelta(days=2)).isoformat())
    plus.set_exam_time(U, 3, "09:00")
    path, info = plus.study_slip_file(U)
    body = Path(path).read_text(encoding="utf-8")
    check("ورقة: فيه الامتحان", "أقرب امتحان: مستوى 3" in body, body[:400])
    check("ورقة: فاضل يومين", "فاضل 2 يوم" in body, body[:400])
    check("ورقة: فيه الوقت", "الساعة 09:00" in body, body[:400])
    check("ورقة: فيه درس مستحق", "م3" in body, body[:600])
    check("ورقة: فيه خطأ مفتوح", "أخطاء مفتوحة: 1" in body, body[:800])
    check("ورقة: فيه تفصيل الخطأ", "م3 سؤال 5" in body, body[:900])
    check("ورقة: فيه علامة التعلّم", "☐" in body, body[:900])

    # ---------- ٣) كشف امتحانات الفصل: بيانات
    plus.set_level_exam(U, 3, (t + dt.timedelta(days=2)).isoformat())
    plus.set_level_exam(U2, 2, (t + dt.timedelta(days=2)).isoformat())
    plus.set_level_exam(U, 1, t.isoformat())
    path, info = plus.class_exams_slip(21)
    check("كشف: اتجهّز", bool(path), info)
    check("كشف: اسم الملف", info == "class-exams.txt", info)
    body = Path(path).read_text(encoding="utf-8")
    check("كشف: فيه العنوان", "كشف امتحانات الفصل" in body, body[:200])
    check("كشف: فيه النهارده", "النهارده" in body, body[:500])
    check("كشف: فيه فاضل يومين", "فاضل 2 يوم" in body, body[:600])
    check("كشف: فيه عدد الطلاب", "2 طالب" in body, body[:600])
    check("كشف: فيه المستويات", "م3: 1" in body or "م2: 1" in body, body[:700])
    check("كشف: فيه الأسماء", "يوسف" in body or "سارة" in body, body[:800])
    check("كشف: إجمالي الأيام", "إجمالي الأيام اللي فيها امتحانات: 2" in body, body[-300:])

    # ---------- ٥) الأوامر متسجلة
    cbs = [getattr(h, "callback", None) for h in plus.command_handlers()]
    check("أمر studyslip متسجل", plus.cmd_studyslip in cbs, "")
    check("أمر classexamslip متسجل", plus.cmd_classexamslip in cbs, "")

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
