#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examlogfile (كشف الامتحانات) + /confslip (كشف الثقة) — كوريو.

    python tests/examlogfile_confslip_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-elc-")
os.environ["DB_PATH"] = str(Path(TMP) / "elc.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 371701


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

    # ---------- ١) كشف الامتحانات: مفيش بيانات
    path, info = plus.exam_log_file(U)
    check("امتحانات: مفيش بيانات", path is None, info)
    check("امتحانات: توجيه", "/examdate" in info, info)

    # ---------- ٢) كشف الامتحانات: موعد + هدف + وقت ومكان
    plus.set_level_exam(U, 3, (t + dt.timedelta(days=4)).isoformat())
    plus.set_exam_time(U, 3, "09:00")
    plus.set_exam_place(U, 3, "قاعة 3")
    plus.set_exam_goal(U, 3, 85)
    path, info = plus.exam_log_file(U)
    check("امتحانات: اتجهّز", bool(path), info)
    check("امتحانات: اسم الملف", info == "exam-log.txt", info)
    body = Path(path).read_text(encoding="utf-8")
    check("امتحانات: فيه العنوان", "كشف امتحاناتي" in body, body[:200])
    check("امتحانات: فيه المستوى", "مستوى 3" in body, body[:400])
    check("امتحانات: فيه الموعد", "فاضل 4 يوم" in body, body[:400])
    check("امتحانات: فيه الوقت", "الساعة 09:00" in body, body[:500])
    check("امتحانات: فيه المكان", "المكان قاعة 3" in body, body[:500])
    check("امتحانات: فيه الهدف", "هدفك: 85%" in body, body[:600])

    # ---------- ٣) كشف الثقة: مفيش تقييمات
    path, info = plus.conf_slip_file(U)
    check("ثقة: مفيش تقييمات", path is None, info)
    check("ثقة: توجيه", "/rate" in info, info)

    # ---------- ٤) كشف الثقة: بيانات
    ok, msg = plus.set_lesson_conf(U, 3, 1, 2)
    check("ثقة درس ١ اتسجلت", ok is True, msg)
    ok, msg = plus.set_lesson_conf(U, 3, 2, 5)
    check("ثقة درس ٢ اتسجلت", ok is True, msg)
    path, info = plus.conf_slip_file(U)
    check("ثقة: اتجهّز", bool(path), info)
    check("ثقة: اسم الملف", info == "conf-slip.txt", info)
    body = Path(path).read_text(encoding="utf-8")
    check("ثقة: فيه العنوان", "كشف ثقتي في الدروس" in body, body[:200])
    check("ثقة: فيه المستوى", "مستوى 3" in body, body[:400])
    check("ثقة: فيه الضعيف", "2/٥ — درس 1" in body, body[:600])
    check("ثقة: فيه القوي", "5/٥ — درس 2" in body, body[:700])
    check("ثقة: الترتيب الأضعف الأول", body.index("2/٥ — درس 1") < body.index("5/٥ — درس 2"),
          body[:600])
    check("ثقة: الإجمالي", "إجمالي الدروس المقيّمة: 2 · منها ضعيفة (٢/٥ أو أقل): 1" in body,
          body[-300:])
    check("ثقة: توجيه للخطة", "/confplan" in body, body[-200:])

    # ---------- ٥) الأوامر متسجلة
    cbs = [getattr(h, "callback", None) for h in plus.command_handlers()]
    check("أمر examlogfile متسجل", plus.cmd_examlogfile in cbs, "")
    check("أمر confslip متسجل", plus.cmd_confslip in cbs, "")

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
