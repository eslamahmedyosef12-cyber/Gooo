#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examslip (كشف امتحانات المستويات كملف) + /mistakerate (نسبة إغلاق الأخطاء) — كوريو.

    python tests/examslip_mistakerate_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-esl-")
os.environ["DB_PATH"] = str(Path(TMP) / "esl.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 370701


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

    # ---------- ١) كشف الامتحانات: مفيش مواعيد
    path, info = plus.exam_slip(U)
    check("مفيش امتحانات: مفيش ملف", path is None, info)
    check("الرسالة بتوجه لـ examdate", "/examdate" in info, info)

    # ---------- ٢) كشف الامتحانات: مواعيد + وقت + مكان + هدف
    plus.set_level_exam(U, 2, t.isoformat())
    plus.set_level_exam(U, 3, (t + dt.timedelta(days=5)).isoformat())
    ok, msg = plus.set_exam_time(U, 3, "09:00")
    check("وقت الامتحان اتسجل", ok is True, msg)
    ok, msg = plus.set_exam_place(U, 3, "قاعة 3")
    check("مكان الامتحان اتسجل", ok is True, msg)
    plus.set_exam_goal(U, 3, 85)

    path, info = plus.exam_slip(U)
    check("الكشف اتجهّز", bool(path), info)
    check("اسم ملف الكشف", info == "exams-slip.txt", info)
    body = Path(path).read_text(encoding="utf-8")
    check("فيه العنوان", "كشف امتحانات المستويات" in body, body[:200])
    check("فيه تاريخ التوليد", t.isoformat() in body, body[:200])
    check("فيه مستوى 3", "مستوى 3" in body, body[:400])
    check("فيه فاضل 5 يوم", "فاضل 5 يوم" in body, body[:400])
    check("فيه النهارده للمستوى 2", "النهارده" in body, body[:400])
    check("فيه وقت الامتحان", "الساعة 09:00" in body, body[:500])
    check("فيه مكان الامتحان", "المكان قاعة 3" in body, body[:500])
    check("فيه الهدف", "هدفك 85%" in body, body[:500])
    check("فيه أقرب امتحان", "أقرب امتحان: مستوى 2" in body, body[-200:])
    check("الأمر متسجل", plus.cmd_examslip in [getattr(h, "callback", None)
                                              for h in plus.command_handlers()])

    # ---------- ٣) امتحان فات
    plus.set_level_exam(U, 4, (t - dt.timedelta(days=3)).isoformat())
    path, info = plus.exam_slip(U)
    body = Path(path).read_text(encoding="utf-8")
    check("الامتحان اللي فات مكتوب فات", "فات من 3 يوم" in body, body[:800])

    # ---------- ٤) نسبة إغلاق الأخطاء: مفيش بيانات
    txt = plus.mistake_rate_text(U)
    check("مفيش أخطاء: رسالة فاضية", "مفيش أخطاء مسجلة" in txt, txt[:200])

    # ---------- ٥) نسبة إغلاق الأخطاء: بيانات
    for q in (1, 2, 3, 4, 5):
        plus._exec("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
                   "VALUES(?,?,?,?,?,?)", (U, 3, q, 2, 1 if q <= 3 else 0, t.isoformat()))
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
               "VALUES(?,?,?,?,?,?)", (U, 2, 1, 1, 0, t.isoformat()))
    rows = plus.mistake_rate_rows(U)
    check("مستويين في التقرير", len(rows) == 2, rows)
    lv3 = [r for r in rows if r["level"] == 3][0]
    check("مستوى 3: 5 غلطات", lv3["n"] == 5, lv3)
    check("مستوى 3: 3 مقفولين", lv3["closed"] == 3, lv3)
    check("مستوى 3: 60%", int(round(lv3["rate"])) == 60, lv3)
    txt = plus.mistake_rate_text(U)
    check("فيه العنوان", "نسبة إغلاق أخطائك" in txt, txt[:200])
    check("فيه مستوى 3 بنسبة 60", "مستوى 3: <b>60%</b>" in txt, txt[:400])
    check("فيه الإجمالي", "الإجمالي: <b>50%</b>" in txt, txt[:600])
    check("فيه المستوى الأكتر احتياجًا", "مستوى 3" in txt.split("أكتر مستوى محتاج شغل")[-1],
          txt[-300:])
    check("الأمر متسجل", plus.cmd_mistakerate in [getattr(h, "callback", None)
                                                 for h in plus.command_handlers()])

    # ---------- ٦) كل الغلطات مقفولة
    plus._exec("UPDATE mistakes SET mastered=1 WHERE user_id=?", (U,))
    txt = plus.mistake_rate_text(U)
    check("كله مقفول: 100%", "الإجمالي: <b>100%</b>" in txt, txt[:600])
    check("كله مقفول: رسالة تشجيع", "كل غلطاتك مقفولة" in txt, txt[-200:])

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
