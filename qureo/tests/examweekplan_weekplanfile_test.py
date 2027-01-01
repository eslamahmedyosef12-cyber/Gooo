#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examweekplan (خطة أسبوع الامتحانات) + /weekplanfile (خطة الأسبوع كملف) — كوريو.

    python tests/examweekplan_weekplanfile_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-ewp-")
os.environ["DB_PATH"] = str(Path(TMP) / "ewp.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 371601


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

    # ---------- ١) أسبوع الامتحانات: مفيش مواعيد
    txt = plus.exam_week_plan_text(U, 7)
    check("أسبوع: فيه العنوان", "خطة أسبوع الامتحانات" in txt, txt[:200])
    check("أسبوع: مفيش امتحانات", "مفيش امتحانات مسجلة" in txt, txt[:300])
    check("أسبوع: توجيه", "/examdate" in txt, txt[:400])

    # ---------- ٢) أسبوع الامتحانات: امتحان بعد يومين
    plus.set_level_exam(U, 3, (t + dt.timedelta(days=2)).isoformat())
    txt = plus.exam_week_plan_text(U, 7)
    check("أسبوع: النهارده", "النهارده" in txt, txt[:400])
    check("أسبوع: بكرة", "بكرة" in txt, txt[:500])
    check("أسبوع: الامتحان ظاهر", "⚠️ امتحان م3" in txt, txt[:700])
    check("أسبوع: ورقة الامتحان", "/examday 3" in txt, txt[:700])
    check("أسبوع: تسخين", "/examwarm 3" in txt, txt[:700])
    check("أسبوع: مراجعة المستوى", "مراجعة م3" in txt, txt[:500])
    check("أسبوع: خطة المستوى", "/levelplan 3" in txt, txt[:600])
    check("أسبوع: ٧ أيام", txt.count("<b>") >= 7, txt.count("<b>"))

    # ---------- ٣) أسبوع الامتحانات: امتحان بره النافذة
    plus.set_level_exam(U, 3, (t + dt.timedelta(days=30)).isoformat())
    txt = plus.exam_week_plan_text(U, 7)
    check("أسبوع: البعيد مش ظاهر", "⚠️ امتحان" not in txt, txt[:600])

    # ---------- ٤) خطة الأسبوع كملف
    db.mark_lesson(U, 1, 1)
    path, info = plus.week_plan_file(U)
    check("خطة: اتجهّزت", bool(path), info)
    check("خطة: اسم الملف", info == "week-plan.txt", info)
    body = Path(path).read_text(encoding="utf-8")
    check("خطة: فيه العنوان", "خطة الأسبوع" in body, body[:200])
    check("خطة: فيه التاريخ", t.isoformat() in body, body[:200])
    check("خطة: فيه مربع تعلّم", "[ ]" in body, body[:600])
    check("خطة: فيه إجمالي الدروس", "إجمالي الدروس في الخطة:" in body, body[-300:])

    # ---------- ٥) الأوامر متسجلة
    cbs = [getattr(h, "callback", None) for h in plus.command_handlers()]
    check("أمر examweekplan متسجل", plus.cmd_examweekplan in cbs, "")
    check("أمر weekplanfile متسجل", plus.cmd_weekplanfile in cbs, "")

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
