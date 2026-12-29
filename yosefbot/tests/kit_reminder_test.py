#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: الشنطة في تذكير الصبح والبريف (البوت الخاص)."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-kit2-")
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

    morning = dt.datetime.combine(dt.date.fromisoformat(plus.today()), dt.time(8, 30))
    st = plus.load()
    st["last_morning"] = ""
    plus.save(st)
    note = plus.reminder_due(morning)
    check("مفيش شنطة من غير امتحان", note and "شنطة" not in note, (note or "")[:400])

    plus.set_exam("fiqh", (dt.date.fromisoformat(plus.today()) + dt.timedelta(days=1)).isoformat())
    plus.kit_done(2)
    st = plus.load()
    st["last_morning"] = ""
    plus.save(st)
    note = plus.reminder_due(morning)
    check("التذكير فيه الشنطة", note and "شنطة الامتحان" in note, (note or "")[:600])
    check("فيه العدد", note and "1</b> من <b>6" in note, (note or "")[:600])

    b = plus.brief_text()
    check("البريف فيه الشنطة", "الشنطة:" in b and "1</b> من <b>6" in b, b[:600])

    # امتحان بعيد: مفيش سطر شنطة
    plus.set_exam("fiqh", (dt.date.fromisoformat(plus.today()) + dt.timedelta(days=20)).isoformat())
    b2 = plus.brief_text()
    check("البعيد مفيش شنطة", "الشنطة:" not in b2, b2[:400])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الشنطة في التذكيرات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
