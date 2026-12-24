#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار تقدم الأسبوع لكل مادة + تنبيهات التذكير المسائي (البوت الخاص).

    python yosefbot/tests/weekdelta_reminder_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-wd-")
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
    st["plan_assigned"] = {}
    st["notes"] = {}
    st["notes_reviewed"] = {}
    st["remind"] = {"on": True, "time": "20:00", "morning": "08:00",
                    "morning_on": False, "last_morning": ""}
    st["last_remind"] = ""
    plus.save(st)
    return plus.load()


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس %d" % i} for i in range(1, 6)]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس %d" % i} for i in range(1, 4)]},
    ])
    today = dt.date.today()

    # ---------- مفيش إنجاز
    reset()
    text = plus.week_delta_text()
    check("مفيش إنجاز", "مفيش إنجاز" in text, text[:100])
    check("الجدول فاضي", plus.subject_week_delta() == [])

    # ---------- إنجاز هذا الأسبوع واللي فات
    reset()
    st = plus.load()
    this_week = (today - dt.timedelta(days=1)).isoformat()
    last_week = (today - dt.timedelta(days=9)).isoformat()
    st["items"][plus.key("fiqh", "درس 1")] = {"done": this_week, "reviews": 0, "next": "", "saved": False}
    st["items"][plus.key("fiqh", "درس 2")] = {"done": this_week, "reviews": 0, "next": "", "saved": False}
    st["items"][plus.key("alg", "درس 1")] = {"done": last_week, "reviews": 0, "next": "", "saved": False}
    plus.save(st)

    rows = plus.subject_week_delta(plus.load())
    fiqh = next(r for r in rows if r["sid"] == "fiqh")
    alg = next(r for r in rows if r["sid"] == "alg")
    check("الفقه ٢ هذا الأسبوع", fiqh["this_week"] == 2, fiqh)
    check("الفقه ٠ اللي فات", fiqh["last_week"] == 0, fiqh)
    check("الجبر ٠ هذا الأسبوع", alg["this_week"] == 0, alg)
    check("الجبر ١ اللي فات", alg["last_week"] == 1, alg)
    check("الفرق صح", fiqh["diff"] == 2, fiqh)

    text = plus.week_delta_text()
    check("النص فيه الفقه", "الفقه" in text, text[:300])
    check("النص فيه الإجمالي", "الإجمالي" in text, text[-200:])
    check("النص فيه مقارنة", "مقابل" in text, text[-200:])

    # ---------- التذكير المسائي فيه ملاحظات ومتأخرات
    reset()
    st = plus.load()
    st["notes"][plus.key("fiqh", "درس 1")] = "ملاحظة مهمة"
    old = (today - dt.timedelta(days=5)).isoformat()
    for i in range(1, 5):
        st["plan_assigned"][plus.key("fiqh", "درس %d" % i)] = old
    plus.save(st)

    evening = dt.datetime(today.year, today.month, today.day, 20, 30)
    text = plus.reminder_due(now=evening)
    check("التذكير المسائي اشتغل", text is not None, text)
    check("فيه تنبيه ملاحظات", "notesreview" in (text or ""), (text or "")[:400])
    check("فيه تنبيه متأخرات", "catchup" in (text or ""), (text or "")[:500])

    # من غير ملاحظات ولا متأخرات: مفيش التنبيهات
    reset()
    evening = dt.datetime(today.year, today.month, today.day, 20, 30)
    text = plus.reminder_due(now=evening) or ""
    check("من غير تنبيهات زيادة", "notesreview" not in text and "catchup" not in text, text[:300])

    # ---------- الأمر
    out = plus.handle_command("/delta", sections=plus.SECTIONS)
    check("أمر /delta شغال", out and "تقدمك لكل مادة" in out[0], out and out[0][:80])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        for f in FAILS:
            print(" -", f)
        return 1
    print("كل اختبارات تقدم الأسبوع والتذكير الذكي ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
