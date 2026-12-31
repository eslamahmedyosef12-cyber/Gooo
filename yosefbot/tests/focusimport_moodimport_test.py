#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /focusimport (جلسات بأثر رجعي) + /moodimport (طاقة دفعة) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-fmi-")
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
    t = plus.now_local().date()

    # ---------- ١) جلسات تركيز
    ok, msg = plus.focus_import("", plus.load())
    check("نص فاضي مرفوض", ok is False, msg)
    ok, msg = plus.focus_import("abc", plus.load())
    check("مش رقم مرفوض", ok is False, msg)
    check("الرسالة فيها الشكل", "الشكل" in msg, msg)

    ok, msg = plus.focus_import("45 | 30", plus.load())
    check("جلستين النهارده", ok is True and "<b>2</b>" in msg, msg)
    st = plus.load()
    check("الدقايق ٧٥", int(st["minutes"]) == 75, st["minutes"])
    check("دقايق النهارده ٧٥", int(st["minutes_by_day"][t.isoformat()]) == 75,
          st["minutes_by_day"])
    check("جلسات ٢", int(st["focus_sessions"]) == 2, st["focus_sessions"])
    check("السجل فيه ٢", len(st["sessions_log"]) == 2, st["sessions_log"])

    y = (t - dt.timedelta(days=3)).isoformat()
    ok, msg = plus.focus_import("%s:60" % y, plus.load())
    check("جلسة بتاريخ نجحت", ok is True, msg)
    st = plus.load()
    check("دقايق اليوم القديم ٦٠", int(st["minutes_by_day"][y]) == 60, st["minutes_by_day"])
    check("الإجمالي ١٣٥", int(st["minutes"]) == 135, st["minutes"])
    check("سجل اليوم القديم بتاريخه", st["sessions_log"][-1]["ts"].startswith(y),
          st["sessions_log"][-1])

    future = (t + dt.timedelta(days=2)).isoformat()
    ok, msg = plus.focus_import("%s:30" % future, plus.load())
    check("المستقبل مرفوض", ok is False, msg)
    ok, msg = plus.focus_import("0", plus.load())
    check("صفر دقيقة مرفوض", ok is False, msg)
    ok, msg = plus.focus_import("700", plus.load())
    check("٧٠٠ دقيقة مرفوض", ok is False, msg)

    # ---------- ٢) طاقة دفعة
    ok, msg = plus.mood_import("", plus.load())
    check("نص فاضي مرفوض", ok is False, msg)
    ok, msg = plus.mood_import("%s:4 | %s:3" % (y, t.isoformat()), plus.load())
    check("طاقة يومين اتسجلت", ok is True and "<b>2</b>" in msg, msg)
    st = plus.load()
    check("مفتاحين في الطاقة", len(st["mood"]) == 2, st["mood"])
    check("طاقة اليوم ٣", int(st["mood"][t.isoformat()]) == 3, st["mood"])
    check("طاقة اليوم القديم ٤", int(st["mood"][y]) == 4, st["mood"])

    ok, msg = plus.mood_import("%s:9" % y, plus.load())
    check("طاقة ٩ مرفوضة", ok is False, msg)
    ok, msg = plus.mood_import("%s:0" % y, plus.load())
    check("طاقة ٠ مرفوضة", ok is False, msg)
    ok, msg = plus.mood_import("%s:4 | كلام" % y, plus.load())
    check("المختلط بيسجل الصح", ok is True and "<b>1</b>" in msg, msg)
    check("الطاقة لسه ٤", int(plus.load()["mood"][y]) == 4, plus.load()["mood"])

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
