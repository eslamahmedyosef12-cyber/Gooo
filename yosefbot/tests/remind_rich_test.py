#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: تذكير الصبح بحصصك + تذكير المسا بهدف الصفحات (البوت الخاص).

    python yosefbot/tests/remind_rich_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-rr-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}, {"t": "الصلاة"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}]},
    ])

    today_d = plus.now_local().date()
    morning = dt.datetime.combine(today_d, dt.time(8, 30))
    evening = dt.datetime.combine(today_d, dt.time(20, 30))

    # تذكير الصبح من غير حصص
    note = plus.reminder_due(morning)
    check("الصبح طلع", bool(note), note)
    check("مفيش سطر حصص", "حصص النهارده" not in (note or ""), (note or "")[:300])

    # نحضّر حصة النهارده فيها فاضل
    plus.class_add(plus.DAY_AR[today_d.weekday()], 1, "fiqh")
    st = plus.load()
    st["last_morning"] = ""
    plus.save(st)

    note = plus.reminder_due(morning)
    check("فيه حصص", "حصص النهارده" in (note or ""), (note or "")[:500])
    check("فيه اسم المادة", "الفقه" in (note or ""), (note or "")[:500])
    check("فيه الفاضل", "فاضل" in (note or ""), (note or "")[:500])

    # المسا: هدف الصفحات
    plus.set_book_goal(10)
    plus.book_add("fiqh", "الفقه الميسر", 100)
    plus.book_set_page(1, 4)
    st = plus.load()
    st["last_remind"] = ""
    plus.save(st)

    note = plus.reminder_due(evening)
    check("المسا طلع", bool(note), note)
    check("فيه هدف الصفحات", "هدف الصفحات" in (note or ""), (note or "")[:700])
    check("فيه الفاضل", "فاضل" in (note or ""), (note or "")[:700])

    # هدف اتحقق
    plus.book_set_page(1, 20)
    st = plus.load()
    st["last_remind"] = ""
    plus.save(st)
    note = plus.reminder_due(evening)
    check("اتحقق", "خلصته" in (note or ""), (note or "")[:700])

    # كلام مدرس النهارده
    plus.tnote_add("fiqh", "ركز على أحكام السهو")
    st = plus.load()
    st["last_remind"] = ""
    plus.save(st)
    note = plus.reminder_due(evening)
    check("فيه كلام مدرس", "كلام مدرس" in (note or ""), (note or "")[:800])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات التذكيرات-الغنية ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
