#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار تذكيرات بأيام محددة + التأجيل (البوت الخاص).

    python yosefbot/tests/reminder_days_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-remdays-")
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


def fresh():
    st = plus.load()
    st["reminders"] = []
    plus.save(st)
    return plus.load()


def sunday():
    d = dt.datetime(2026, 12, 21, 18, 31)  # الاتنين
    while d.weekday() != 6:
        d += dt.timedelta(days=1)
    return d


def main():
    plus.update_sections([{"k": "fiqh", "n": "الفقه", "items": [{"t": "درس ١"}]}])

    # ---------- تحليل الأيام
    check("sun,tue بيتحولوا لأرقام", plus.parse_days("sun,tue")[0] == [1, 6], plus.parse_days("sun,tue"))
    check("أسماء عربية", plus.parse_days("الأحد,الثلاثاء")[0] == [1, 6])
    check("كل يوم معناها مفيش قيد", plus.parse_days("daily")[0] == [])
    check("يوم غلط بيرجّع خطأ", plus.parse_days("xyz")[0] is None)
    check("ليبل الأيام", plus.days_label([6]) == "الأحد", plus.days_label([6]))
    check("ليبل كل يوم", plus.days_label([]) == "كل يوم")

    # ---------- تذكير بيوم واحد
    st = fresh()
    ok, msg = plus.add_reminder("فقه", "18:30", st, days=[6])
    check("التذكير اتضاف", ok, msg)
    check("رسالة فيها اليوم", "الأحد" in msg, msg)

    sun = sunday()
    due = plus.due_reminders(now=sun, st=plus.load())
    check("بيوصل يوم الأحد", any("فقه" in x for x in due), due)

    st = fresh()
    plus.add_reminder("فقه", "18:30", st, days=[6])
    mon = sun - dt.timedelta(days=6)  # الاتنين اللي قبله
    due = plus.due_reminders(now=mon.replace(hour=20), st=plus.load())
    check("مش بيوصل يوم الاتنين", not due, due)

    # ---------- من غير أيام = كل يوم
    st = fresh()
    plus.add_reminder("مراجعة", "07:00", st)
    due = plus.due_reminders(now=mon.replace(hour=7, minute=5), st=plus.load())
    check("كل يوم بيوصل", any("مراجعة" in x for x in due), due)

    # ---------- تغيير أيام تذكير موجود
    st = fresh()
    plus.add_reminder("فقه", "18:30", st)
    ok, msg = plus.set_reminder_days(1, "sun,wed", plus.load())
    check("تغيير الأيام نجح", ok and "الأحد" in msg and "الأربع" in msg, msg)
    ok, msg = plus.set_reminder_days(9, "sun", plus.load())
    check("رقم غلط بيترفض", not ok, msg)

    # ---------- التأجيل
    st = fresh()
    plus.add_reminder("فقه", "18:30", st)
    ok, msg = plus.snooze_reminder(1, 30, plus.load())
    check("التأجيل اتسجل", ok, msg)

    st = plus.load()
    st["reminders"][0]["snooze"] = (sun + dt.timedelta(minutes=10)).isoformat(timespec="minutes")
    plus.save(st)
    due = plus.due_reminders(now=sun, st=plus.load())
    check("متأجل مش بيوصل قبل معاده", not due, due)

    st = plus.load()
    st["reminders"][0]["snooze"] = (sun - dt.timedelta(minutes=1)).isoformat(timespec="minutes")
    plus.save(st)
    due = plus.due_reminders(now=sun, st=plus.load())
    check("بيوصل بعد معاد التأجيل", any("بعد التأجيل" in x for x in due), due)
    check("التأجيل اتمسح بعد الإرسال", not (plus.load()["reminders"][0].get("snooze")))

    # ---------- نص القائمة
    st = fresh()
    plus.add_reminder("فقه", "18:30", st, days=[6])
    text = plus.reminders_text(plus.load())
    check("القائمة بتوضح الأيام", "الأحد" in text, text)
    check("القائمة فيها أمر التأجيل", "snooze" in text)

    # ---------- الأمر نفسه
    st = fresh()
    out = plus.handle_command("/remind add 18:30 فقه sun", sections=plus.SECTIONS)
    check("أمر الإضافة بأيام", out and "الأحد" in out[0], out and out[0])
    out = plus.handle_command("/remind days 1 daily", sections=plus.SECTIONS)
    check("أمر تغيير الأيام", out and "كل يوم" in out[0], out and out[0])
    out = plus.handle_command("/remind snooze 1 15", sections=plus.SECTIONS)
    check("أمر التأجيل", out and "اتأجل" in out[0], out and out[0])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        for f in FAILS:
            print(" -", f)
        return 1
    print("كل اختبارات التذكيرات بالأيام والتأجيل ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
