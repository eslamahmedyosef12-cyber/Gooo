#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /kitcheck وتذكير الشنطة المسائي (البوت الخاص)."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-kc-")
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

    t = plus.kit_check_text()
    check("فيه العد", "جاهز: <b>0</b>" in t, t[:300])
    check("فيه ناقص", "ناقص:" in t, t[:300])
    check("قائمة الناقص", len(plus.kit_missing()) == len(plus.KIT_DEFAULT), plus.kit_missing())

    for i in range(1, len(plus.KIT_DEFAULT) + 1):
        plus.kit_done(i)
    check("كله جاهز", "كل حاجة موجودة" in plus.kit_check_text(), plus.kit_check_text()[:300])
    check("مفيش ناقص", not plus.kit_missing(), plus.kit_missing())

    # تذكير مسائي
    plus.kit_reset()
    plus.set_exam("fiqh", (dt.date.fromisoformat(plus.today()) + dt.timedelta(days=1)).isoformat())
    early = dt.datetime.combine(dt.date.fromisoformat(plus.today()), dt.time(10, 0))
    late = dt.datetime.combine(dt.date.fromisoformat(plus.today()), dt.time(20, 0))
    check("قبل ٦ مفيش", plus.kit_reminder_text(now=early) is None, plus.kit_reminder_text(now=early))
    note = plus.kit_reminder_text(now=late)
    check("بعد ٦ فيه", note and "شنطتك ناقصة" in note, (note or "")[:300])
    check("فيه اسم المادة", note and "الفقه" in note, (note or "")[:300])
    check("مش بيتكرر", plus.kit_reminder_text(now=late) is None, plus.kit_reminder_text(now=late))

    # شنطة كاملة
    st = plus.load()
    st["kit_remind_day"] = ""
    plus.save(st)
    for i in range(1, len(plus.KIT_DEFAULT) + 1):
        plus.kit_done(i)
    check("كاملة مفيش تذكير", plus.kit_reminder_text(now=late) is None, plus.kit_reminder_text(now=late))

    # امتحان بعد ٥ أيام
    plus.kit_reset()
    plus.set_exam("fiqh", (dt.date.fromisoformat(plus.today()) + dt.timedelta(days=5)).isoformat())
    st = plus.load()
    st["kit_remind_day"] = ""
    plus.save(st)
    check("بعيد مفيش تذكير", plus.kit_reminder_text(now=late) is None, plus.kit_reminder_text(now=late))

    res = plus.handle_command("/kitcheck")
    check("الأمر شغال", res and "فحص شنطة الامتحان" in res[0], (res or [""])[0][:150])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات فحص الشنطة وتذكيرها ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
