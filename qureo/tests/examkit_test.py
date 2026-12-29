#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examkit (شنطة الامتحان) في كوريو."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-kit-")
os.environ["DB_PATH"] = str(Path(TMP) / "kit.db")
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
    uid = 7101
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")

    items = plus.kit_items(uid)
    check("عناصر افتراضية", len(items) == len(plus.KIT_DEFAULT) and not items[0]["done"], items)

    t = plus.kit_text(uid)
    check("فيه العنوان", "شنطة الامتحان" in t, t[:200])
    check("فيه العد", "جاهز: <b>0</b>" in t, t[:400])
    check("مفيش امتحان", "مفيش امتحان متسجل" in t, t[:300])

    ok, msg = plus.kit_done(uid, 1)
    check("اتعلم عنصر", ok and "اتعلّم" in msg, msg)
    t = plus.kit_text(uid)
    check("العد اتغير", "جاهز: <b>1</b>" in t, t[:400])

    ok2, msg2 = plus.kit_done(uid, 1)
    check("اتشال", ok2 and "اتشال" in msg2, msg2)
    check("العد رجع", "جاهز: <b>0</b>" in plus.kit_text(uid), plus.kit_text(uid)[:300])

    ok3, msg3 = plus.kit_done(uid, 99)
    check("رقم غلط", not ok3, msg3)
    ok4, msg4 = plus.kit_done(uid, "كلام")
    check("نص مرفوض", not ok4, msg4)

    ok5, msg5 = plus.kit_add(uid, "كوباية شاي")
    check("اتضافت", ok5 and "كوباية شاي" in plus.kit_text(uid), msg5)
    ok6, msg6 = plus.kit_add(uid, "كوباية شاي")
    check("مكررة مرفوضة", not ok6, msg6)
    ok7, msg7 = plus.kit_add(uid, "ا")
    check("قصيرة مرفوضة", not ok7, msg7)

    # عدّاد الامتحان
    plus.set_level_exam(uid, 2, (plus.today() + dt.timedelta(days=1)).isoformat())
    t = plus.kit_text(uid)
    check("فيه الامتحان", "امتحان مستوى 2" in t, t[:400])
    check("فيه بكرة", "بكرة" in t, t[:400])

    plus.kit_reset(uid)
    items = plus.kit_items(uid)
    check("اتصفّر", len(items) == len(plus.KIT_DEFAULT), items)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات شنطة الامتحان ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
