#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار الراحة /break وساعاتك على اليوم /hoursplan (البوت الخاص).

    python yosefbot/tests/break_hoursplan_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-bh-")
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


def reset():
    st = plus.load()
    st["sessions_log"] = []
    st["minutes_by_day"] = {}
    plus.save(st)
    return plus.load()


def main():
    reset()

    # ---------- نصايح الراحة حسب الطول
    tip = plus.break_tip(95)
    check("جلسة طويلة", "طويلة" in tip and "10" in tip or "١٠" in tip, tip)
    tip = plus.break_tip(50)
    check("جلسة كويسة", "كويسة" in tip, tip)
    tip = plus.break_tip(25)
    check("جلسة قصيرة", "قصيرة" in tip, tip)
    tip = plus.break_tip(5)
    check("جلسة صغيرة", "قصيرة" in tip, tip)

    # ---------- مفيش جلسات
    text = plus.break_text()
    check("النص بيشرح", "لسه مفيش جلسات" in text, text[:150])

    # ---------- آخر جلسة
    st = plus.load()
    st["sessions_log"] = [{"ts": plus.today() + "T10:00:00", "min": 25},
                          {"ts": plus.today() + "T12:00:00", "min": 60}]
    st["minutes_by_day"] = {plus.today(): 85}
    plus.save(st)
    text = plus.break_text()
    check("النص فيه آخر جلسة", "آخر جلسة" in text and "60" in text, text[:250])
    check("النص فيه نصيحة", "راحة" in text, text)

    # ---------- يوم طويل
    st = plus.load()
    st["minutes_by_day"] = {plus.today(): 150}
    plus.save(st)
    text = plus.break_text()
    check("تحذير اليوم الطويل", "جسمك محتاج راحة" in text, text)

    # ---------- ساعات اليوم
    dist, total = plus.hours_plan()
    check("إجمالي ٨٥", total == 85, total)
    check("الصبح ٢٥", dist["🌅 الصبح"] == 25, dist)
    check("الضهر ٦٠", dist["☀️ الضهر"] == 60, dist)
    check("بالليل صفر", dist["🌙 بالليل"] == 0, dist)

    text = plus.hoursplan_text()
    check("النص فيه الصبح", "الصبح" in text, text[:300])
    check("النص فيه النسبة", "%" in text, text)
    check("النص فيه أكتر وقت", "أكتر وقت" in text, text)
    check("النص فيه الضهر", "الضهر" in text, text)

    # ---------- توزيع متوازن
    st = plus.load()
    st["sessions_log"] = [{"ts": plus.today() + "T09:00:00", "min": 30},
                          {"ts": plus.today() + "T14:00:00", "min": 30},
                          {"ts": plus.today() + "T18:00:00", "min": 30},
                          {"ts": plus.today() + "T21:00:00", "min": 30}]
    plus.save(st)
    dist, total = plus.hours_plan()
    check("إجمالي ١٢٠", total == 120, total)
    text = plus.hoursplan_text()
    check("النص بيقول متوازن", "متوازن" in text, text)

    # ---------- تركيز بالليل
    st = plus.load()
    st["sessions_log"] = [{"ts": plus.today() + "T22:00:00", "min": 60},
                          {"ts": plus.today() + "T02:00:00", "min": 30}]
    plus.save(st)
    dist, total = plus.hours_plan()
    check("الليل ٩٠", dist["🌙 بالليل"] + dist["🌃 بعد نص الليل"] == 90, dist)
    text = plus.hoursplan_text()
    check("تحذير الليل", "بالليل" in text and "النوم" in text, text)

    # ---------- الأوامر
    res = plus.handle_command("/break")
    check("الأمر /break شغال", res is not None and res[0] and "الراحة" in res[0],
          (res or [None])[0])
    res = plus.handle_command("/hoursplan")
    check("الأمر /hoursplan شغال", res is not None and res[0] and "ساعاتك" in res[0],
          (res or [None])[0])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الراحة وساعات اليوم ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
