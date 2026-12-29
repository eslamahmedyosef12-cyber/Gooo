#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examdone (خلّصت امتحان مستوى) في كوريو."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-ed-")
os.environ["DB_PATH"] = str(Path(TMP) / "ed.db")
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
    uid = 7501
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")

    ok, msg = plus.exam_done(uid, 3)
    check("من غير موعد مرفوض", not ok and "مفيش موعد" in msg, msg)
    ok2, msg2 = plus.exam_done(uid, "كلام")
    check("رقم غلط مرفوض", not ok2, msg2)

    plus.set_level_exam(uid, 3, (plus.today() + dt.timedelta(days=1)).isoformat())
    plus.set_exam_time(uid, 3, "09:00")
    plus.set_exam_place(uid, 3, "قاعة 3")
    plus.kit_done(uid, 1)
    check("الشنطة فيها تعليم", plus.kit_items(uid)[0]["done"], plus.kit_items(uid)[0])

    ok3, msg3 = plus.exam_done(uid, 3)
    check("اتقفل", ok3, msg3)
    check("الموعد اتشال", not [e for e in plus.level_exams(uid) if e["lv"] == 3],
          plus.level_exams(uid))
    check("الشنطة اتصفّرت", not plus.kit_items(uid)[0]["done"], plus.kit_items(uid)[0])
    check("المكان اتشال", not plus.exam_meta(uid, 3), plus.exam_meta(uid, 3))
    check("فيه تلميح النتيجة", "/realexam 3" in msg3, msg3[:400])
    check("فيه تلميح المستوى الجاي", "/levelready 4" in msg3, msg3[:400])

    # مستوى تاني لسه متسجل مايتأثرش
    plus.set_level_exam(uid, 4, (plus.today() + dt.timedelta(days=9)).isoformat())
    ok4, msg4 = plus.exam_done(uid, 3)
    check("التاني مرفوض", not ok4, msg4)
    check("مستوى 4 لسه", any(e["lv"] == 4 for e in plus.level_exams(uid)), plus.level_exams(uid))

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات إغلاق الامتحان ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
