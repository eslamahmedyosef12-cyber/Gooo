#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /planstreak و /weekwins في البوت الخاص."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-ps-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}, {"t": "الصلاة"}, {"t": "الزكاة"}]},
    ])
    d0 = dt.date.fromisoformat(plus.today())

    txt = plus.plan_streak_text(plus.load())
    check("من غير إنجاز بيقول", "لسه ما خلصتش" in txt, txt[:140])

    st = plus.load()
    for i, title in enumerate(["الوضوء", "الصلاة", "الزكاة"]):
        st["items"][plus.key("fiqh", title)] = {
            "done": (d0 - dt.timedelta(days=i)).isoformat()}
    plus.save(st)

    d = plus.plan_streak(plus.load())
    check("السلسلة 3", d["streak"] == 3, d)
    check("أطول سلسلة 3", d["best"] == 3, d)
    check("أيام الإنجاز 3", d["days"] == 3, d)
    txt = plus.plan_streak_text(plus.load())
    check("النص فيه السلسلة", "سلسلتك الحالية" in txt, txt[:250])

    st = plus.load()
    st["items"][plus.key("fiqh", "الوضوء")] = {
        "done": (d0 - dt.timedelta(days=1)).isoformat()}
    plus.save(st)
    d = plus.plan_streak(plus.load())
    check("السلسلة اتحسبت صح", d["streak"] == 0 and d["best"] == 2, d)

    # حصيلة الأسبوع
    st = plus.load()
    st["minutes_by_day"] = {(d0 - dt.timedelta(days=1)).isoformat(): 30,
                            (d0 - dt.timedelta(days=2)).isoformat(): 20}
    st["grades"]["fiqh"] = [
        {"s": 16, "m": 20, "w": 0, "t": "اختبار", "d": (d0 - dt.timedelta(days=1)).isoformat()},
    ]
    st["doubts"] = [{"d": plus.today(), "sid": "fiqh", "q": "س", "done": plus.today()}]
    plus.save(st)

    d = plus.week_wins(plus.load())
    check("عدّ الملفات", d["files"] == 3, d)
    check("جمع الدقايق", d["mins"] == 50, d)
    check("عدّ الدرجات", d["grades"] == 1, d)
    check("متوسط الدرجة", int(round(d["avg"])) == 80, d)
    check("عدّ الأسئلة المقفولة", d["doubts"] == 1, d)
    txt = plus.week_wins_text(plus.load())
    check("النص فيه الحصيلة", "حصيلة الأسبوع" in txt, txt[:200])
    check("النص فيه الدقايق", "دقايق تركيز" in txt, txt[:300])

    res = plus.handle_command("/planstreak")
    check("أمر السلسلة شغال", bool(res and res[0]), (res[0][:60] if res else ""))
    res2 = plus.handle_command("/weekwins")
    check("أمر الحصيلة شغال", bool(res2 and res2[0]), (res2[0][:60] if res2 else ""))

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات سلسلة الخطة وحصيلة الأسبوع ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
