#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: وقت ومكان الامتحان (/examtime /examplace) في كوريو."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-em-")
os.environ["DB_PATH"] = str(Path(TMP) / "em.db")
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
    uid = 7401
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")

    t = plus.exam_meta_text(uid)
    check("فاضي", "لسه ما سجلتش" in t, t[:200])

    ok, msg = plus.set_exam_time(uid, 3, "9:5")
    check("وقت مرفوض", not ok, msg)
    ok2, msg2 = plus.set_exam_time(uid, 3, "09:30")
    check("وقت اتسجل", ok2 and "09:30" in msg2, msg2)
    check("متخزن", plus.exam_meta(uid, 3).get("time") == "09:30", plus.exam_meta(uid, 3))
    ok3, msg3 = plus.set_exam_time(uid, 3, "25:00")
    check("وقت غلط اترفض", not ok3, msg3)
    ok4, msg4 = plus.set_exam_time(uid, "كلام", "09:00")
    check("مستوى غلط", not ok4, msg4)

    ok5, msg5 = plus.set_exam_place(uid, 3, "قاعة 3")
    check("مكان اتسجل", ok5 and "قاعة 3" in msg5, msg5)
    ok6, msg6 = plus.set_exam_place(uid, 3, "ا")
    check("مكان قصير مرفوض", not ok6, msg6)

    line = plus.exam_meta_line(uid, 3)
    check("سطر فيه الوقت", "09:30" in line, line)
    check("سطر فيه المكان", "قاعة 3" in line, line)

    t = plus.exam_meta_text(uid)
    check("قائمة فيها المستوى", "مستوى 3" in t, t[:300])

    # في شنطة الامتحان
    plus.set_level_exam(uid, 3, (plus.today() + dt.timedelta(days=2)).isoformat())
    t = plus.kit_text(uid)
    check("الشنطة فيها الوقت", "09:30" in t, t[:600])
    check("الشنطة فيها المكان", "قاعة 3" in t, t[:600])

    # مسح
    ok7, msg7 = plus.set_exam_time(uid, 3, "clear")
    check("اتمسح الوقت", ok7 and not plus.exam_meta(uid, 3).get("time"), msg7)
    check("المكان لسه", plus.exam_meta(uid, 3).get("place") == "قاعة 3", plus.exam_meta(uid, 3))
    ok8, msg8 = plus.set_exam_place(uid, 3, "clear")
    check("اتمسح المكان", ok8 and not plus.exam_meta(uid, 3), msg8)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات وقت ومكان الامتحان ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
