#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار خريطة النشاط وأحسن وقت مذاكرة (البوت الخاص).

    python yosefbot/tests/heat_besttime_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-heat-")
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
    st["items"] = {}
    st["sessions_log"] = []
    st["minutes_by_day"] = {}
    plus.save(st)
    return plus.load()


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس %d" % i} for i in range(1, 6)]},
    ])
    today = dt.date.today()

    # ---------- مفيش بيانات
    reset()
    text = plus.heat_text()
    check("الخريطة بتشتغل من غير بيانات", "خريطة نشاطك" in text, text[:80])
    check("الخريطة بتقول مفيش نشاط", "مفيش نشاط" in text or "مفيش" in text, text[-120:])
    bt = plus.besttime_text()
    check("أحسن وقت بيقول مفيش جلسات", "مفيش جلسات" in bt, bt[:100])

    # ---------- بيانات: ملفين النهارده، ملف أمس، وجلسات
    reset()
    plus.mark("fiqh", "درس 1")
    plus.mark("fiqh", "درس 2")
    st = plus.load()
    yday = (today - dt.timedelta(days=1)).isoformat()
    st["items"][plus.key("fiqh", "درس 3")] = {"done": yday, "reviews": 0, "next": "", "saved": False}
    st["sessions_log"] = [
        {"ts": "%sT21:10:00" % today.isoformat(), "min": 25},
        {"ts": "%sT21:40:00" % today.isoformat(), "min": 25},
        {"ts": "%sT09:05:00" % yday, "min": 15},
    ]
    st["minutes_by_day"] = {today.isoformat(): 50, yday: 15}
    plus.save(st)

    rows = plus.day_activity(days=30)
    check("الخريطة ٣٠ يوم", len(rows) == 30, len(rows))
    last = rows[-1]
    check("آخر يوم هو النهارده", last[0] == today.isoformat(), last)
    check("عدد ملفات النهارده ٢", last[1] == 2, last)
    check("دقايق النهارده ٥٠", last[2] == 50, last)
    check("أمس فيه ملف", rows[-2][1] == 1, rows[-2])

    text = plus.heat_text()
    check("النص فيه العنوان", "خريطة نشاطك" in text)
    check("النص فيه عدد الملفات", "3" in text, text[:400])
    check("النص فيه دقايق التركيز", "65" in text, text[:400])
    check("النص فيه أقوى يوم", "أقوى يوم" in text, text[:500])
    check("الرسم فيه مربعات", any(ch in text for ch in "▁▂▃▄▅▆▇█"), text[:200])

    # ---------- أحسن وقت
    hours, mins = plus.hour_histogram()
    check("ساعة ٢١ فيها جلستين", hours[21] == 2, hours[21])
    check("دقايق ساعة ٢١ = ٥٠", mins[21] == 50, mins[21])
    check("ساعة ٩ فيها جلسة", hours[9] == 1, hours[9])
    check("ساعة ٣ مفيش", hours[3] == 0, hours[3])

    bt = plus.besttime_text()
    check("أحسن وقت = ٢١", "21 بالليل" in bt, bt[:200])
    check("النص فيه كمان تاني أحسن", "كمان" in bt, bt[:300])
    check("النص فيه توزيع اليوم", "بالليل" in bt)
    check("النص فيه نصيحة", "جرّب تحجز" in bt, bt[-200:])

    # ---------- تسميات الساعات
    check("تسمية الصبح", plus._hour_label(7) == "7 الصبح", plus._hour_label(7))
    check("تسمية الضهر", plus._hour_label(12) == "١٢ الضهر", plus._hour_label(12))
    check("تسمية بعد الضهر", plus._hour_label(15) == "15 بعد الضهر", plus._hour_label(15))
    check("تسمية الفجر", plus._hour_label(2) == "2 بعد منتصف الليل", plus._hour_label(2))

    # ---------- الأوامر
    out = plus.handle_command("/heat", sections=plus.SECTIONS)
    check("أمر /heat شغال", out and "خريطة نشاطك" in out[0], out and out[0][:80])
    out = plus.handle_command("/besttime", sections=plus.SECTIONS)
    check("أمر /besttime شغال", out and "أحسن وقت" in out[0], out and out[0][:80])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        for f in FAILS:
            print(" -", f)
        return 1
    print("كل اختبارات خريطة النشاط وأحسن وقت ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
