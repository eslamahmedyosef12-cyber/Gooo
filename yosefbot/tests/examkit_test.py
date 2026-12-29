#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examkit (شنطة الامتحان) في البوت الخاص."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-kit-")
os.environ["DATA_DIR"] = TMP
os.environ["YOSEF_BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["OWNER_ID"] = "7664967160"
os.environ["RATE_MAX"] = "100000"

import plus  # noqa: E402

FAILS = []


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}]},
    ])

    items = plus.kit_items()
    check("افتراضي", len(items) == len(plus.KIT_DEFAULT) and not items[0]["done"], items)

    t = plus.kit_text()
    check("فيه العنوان", "شنطة الامتحان" in t, t[:200])
    check("فيه العد", "جاهز: <b>0</b>" in t, t[:400])
    check("مفيش امتحان", "مفيش امتحان متسجل" in t, t[:300])

    ok, msg = plus.kit_done(1)
    check("اتعلم", ok and "اتعلّم" in msg, msg)
    check("العد اتغير", "جاهز: <b>1</b>" in plus.kit_text(), plus.kit_text()[:300])

    ok2, msg2 = plus.kit_done(1)
    check("اتشال", ok2 and "اتشال" in msg2, msg2)
    ok3, msg3 = plus.kit_done(99)
    check("رقم غلط", not ok3, msg3)

    ok4, msg4 = plus.kit_add("كوباية شاي")
    check("اتضافت", ok4 and "كوباية شاي" in plus.kit_text(), msg4)
    ok5, msg5 = plus.kit_add("كوباية شاي")
    check("مكررة", not ok5, msg5)

    plus.set_exam("fiqh", (dt.date.fromisoformat(plus.today()) + dt.timedelta(days=2)).isoformat())
    t = plus.kit_text()
    check("فيه الامتحان", "الفقه" in t, t[:400])

    res = plus.handle_command("/examkit")
    check("الأمر شغال", res and "شنطة الامتحان" in res[0], (res or [""])[0][:150])
    res = plus.handle_command("/examkit done 2")
    check("أمر التعليم شغال", res and ("اتعلّم" in res[0] or "اتشال" in res[0]),
          (res or [""])[0][:150])
    res = plus.handle_command("/examkit add مياه كمان")
    check("أمر الإضافة شغال", res and "اتضافت" in res[0], (res or [""])[0][:150])

    plus.kit_reset()
    check("اتصفّر", len(plus.kit_items()) == len(plus.KIT_DEFAULT), plus.kit_items())

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات شنطة الامتحان ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
