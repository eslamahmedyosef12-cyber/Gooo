#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: بداية الأسبوع /weekkickoff + دقايق كل مادة /minutesby (البوت الخاص).

    python yosefbot/tests/weekkickoff_minutesby_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-wk-")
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
    today = plus.now_local().date()

    # ---------- minutesby
    d = plus.subject_minutes()
    check("مفيش دقايق", d["total"] == 0 and d["rows"] == [], d)
    check("نص فاضي", "مفيش جلسات" in plus.subject_minutes_text(), plus.subject_minutes_text()[:200])

    plus.log_minutes("30", "fiqh::الوضوء", st=plus.load())
    plus.log_minutes("20", "fiqh::الصلاة", st=plus.load())
    plus.log_minutes("10", "alg::المعادلات", st=plus.load())
    plus.log_minutes("5", st=plus.load())

    d = plus.subject_minutes()
    check("الإجمالي ٦٥", d["total"] == 65, d["total"])
    by = {r["sid"]: r["min"] for r in d["rows"]}
    check("الفقه ٥٠", by.get("fiqh") == 50, by)
    check("الجبر ١٠", by.get("alg") == 10, by)
    check("من غير مادة ٥", by.get("") == 5, by)
    check("الترتيب بالأكبر", d["rows"][0]["sid"] == "fiqh", d["rows"])

    txt = plus.subject_minutes_text()
    check("النص فيه الفقه", "الفقه" in txt, txt[:400])
    check("النص فيه النسبة", "%" in txt, txt[:400])

    # جلسة قديمة مش بتتحسب
    st = plus.load()
    st["sessions_log"].append({"ts": (today - dt.timedelta(days=30)).isoformat() + " 10:00:00",
                               "min": 100, "item": "alg::المعادلات"})
    plus.save(st)
    d = plus.subject_minutes(7)
    check("القديمة مش محسوبة", d["total"] == 65, d["total"])
    d30 = plus.subject_minutes(60)
    check("في ٦٠ يوم بتتحسب", d30["total"] == 165, d30["total"])

    # ---------- weekkickoff
    plus.mark("fiqh", "الوضوء")
    plus.add_grade("fiqh", "18/20", st=plus.load())
    plus.add_mistake_item("fiqh", "غلطة ١", st=plus.load())
    plus.add_mistake_item("alg", "غلطة ٢", st=plus.load())
    plus.add_mistake_item("alg", "غلطة ٣", st=plus.load())
    plus.fix_mistake_item("1", st=plus.load())

    txt = plus.week_kickoff(plus.load())
    check("فيه حصيلة", "الأسبوع اللي فات" in txt, txt[:300])
    check("فيه الملفات", "ملفات خلّصتها" in txt, txt[:400])
    check("فيه الغلطات المفتوحة", "لسه مفتوحة" in txt, txt[:600])
    check("فيه خطة الأسبوع", "خطة" in txt or "اتوزّع" in txt, txt[:800])
    st = plus.load()
    check("الخطة اتوزعت", len(st["plan_assigned"]) > 0, st["plan_assigned"])
    check("فيه خطوتك النهارده", "خطوتك النهارده" in txt, txt[:900])

    # لو الخطة موجودة مايعيدش التوزيع
    before = dict(plus.load()["plan_assigned"])
    txt = plus.week_kickoff(plus.load())
    check("الخطة متغيرتش", plus.load()["plan_assigned"] == before, "changed")

    # ---------- الأوامر موصولة
    res = plus.handle_command("/weekkickoff")
    check("أمر /weekkickoff شغال", bool(res) and bool(res[0]), (res or [""])[0][:80])
    res = plus.handle_command("/minutesby")
    check("أمر /minutesby شغال", bool(res) and bool(res[0]), (res or [""])[0][:80])
    res = plus.handle_command("/minutesby 30")
    check("أمر /minutesby مع أيام", bool(res) and bool(res[0]), (res or [""])[0][:80])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات بداية الأسبوع ودقايق المواد ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
