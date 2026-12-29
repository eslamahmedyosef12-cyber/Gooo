#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: وقت ومكان الامتحان (/examtime /examplace) في البوت الخاص."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-em-")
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

    check("فاضي", "لسه ما سجلتش" in plus.exam_info_text(), plus.exam_info_text()[:200])

    ok, msg = plus.set_exam_time("fiqh", "9:5")
    check("وقت مرفوض", not ok, msg)
    ok2, msg2 = plus.set_exam_time("fiqh", "09:30")
    check("وقت اتسجل", ok2 and "09:30" in msg2, msg2)
    check("متخزن", plus.exam_info(sid="fiqh").get("time") == "09:30", plus.exam_info(sid="fiqh"))
    ok3, msg3 = plus.set_exam_time("xxx", "09:30")
    check("مادة غلط", not ok3, msg3)
    ok4, msg4 = plus.set_exam_time("fiqh", "25:00")
    check("وقت غلط", not ok4, msg4)

    ok5, msg5 = plus.set_exam_place("fiqh", "قاعة 3")
    check("مكان اتسجل", ok5 and "قاعة 3" in msg5, msg5)
    ok6, msg6 = plus.set_exam_place("fiqh", "ا")
    check("مكان قصير", not ok6, msg6)

    line = plus.exam_info_line("fiqh")
    check("سطر فيه الوقت", "09:30" in line, line)
    check("سطر فيه المكان", "قاعة 3" in line, line)

    check("القائمة فيها المادة", "الفقه" in plus.exam_info_text(), plus.exam_info_text()[:300])

    # في الشنطة
    plus.set_exam("fiqh", (dt.date.fromisoformat(plus.today()) + dt.timedelta(days=1)).isoformat())
    t = plus.kit_text()
    check("الشنطة فيها الوقت", "09:30" in t, t[:700])
    check("الشنطة فيها المكان", "قاعة 3" in t, t[:700])

    # مسح
    ok7, msg7 = plus.set_exam_time("fiqh", "clear")
    check("اتمسح الوقت", ok7 and not plus.exam_info(sid="fiqh").get("time"), msg7)
    ok8, msg8 = plus.set_exam_place("fiqh", "clear")
    check("اتمسح المكان", ok8 and not plus.exam_info(sid="fiqh"), msg8)

    res = plus.handle_command("/examtime fiqh 11:15")
    check("الأمر شغال", res and "11:15" in res[0], (res or [""])[0][:150])
    res2 = plus.handle_command("/examplace fiqh قاعة 7")
    check("أمر المكان شغال", res2 and "قاعة 7" in res2[0], (res2 or [""])[0][:150])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات وقت ومكان الامتحان ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
