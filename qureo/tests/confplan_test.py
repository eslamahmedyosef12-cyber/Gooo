#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /confplan (خطة من الثقة) و /examconf (ثقة قبل الامتحان)."""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-cp-")
os.environ["DB_PATH"] = str(Path(TMP) / "cp.db")
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "900001"

import plus  # noqa: E402

FAILS = []


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    plus.db.init_db()
    plus.ensure()
    uid = 6101
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")

    t = plus.conf_plan_text(uid)
    check("خطة فاضية بتشرح", "لسه ما قيّمتش" in t, t[:250])

    plus.set_lesson_conf(uid, 1, 1, 1)
    plus.set_lesson_conf(uid, 1, 2, 2)
    plus.set_lesson_conf(uid, 1, 3, 5)
    t = plus.conf_plan_text(uid)
    check("فيه عدد الدروس الضعيفة", "عندك <b>2</b> درس" in t, t[:400])
    check("فيه النهارده", "النهارده" in t, t[:400])
    check("فيه أمر المراجعة", "/lessonrecap 1 1" in t, t[:400])
    check("الدرس الواثق مش في الخطة", "درس 3" not in t, t[:600])

    t = plus.exam_conf_text(uid)
    check("امتحان: مفيش مواعيد", "مفيش مواعيد امتحانات" in t, t[:250])

    ok, msg = plus.set_level_exam(uid, 1, (plus.today() + __import__("datetime").timedelta(days=2)).isoformat())
    check("اتسجل موعد", ok, msg)
    t = plus.exam_conf_text(uid)
    check("فيه المستوى", "مستوى 1" in t, t[:400])
    check("فيه بعد يومين", "بعد 2 يوم" in t, t[:400])
    check("فيه الدروس الضعيفة", "راجع الأول" in t, t[:500])
    check("فيه خطة المستوى", "/levelplan 1" in t, t[:500])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات خطة الثقة والامتحان ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
