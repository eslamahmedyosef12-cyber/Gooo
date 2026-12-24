#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار مراجعة الأسبوع /reviewweek وسلسلة التركيز /focusstreak (البوت الخاص).

    python yosefbot/tests/reviewweek_focusstreak_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-rw-")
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
    st["minutes_by_day"] = {}
    plus.save(st)
    return plus.load()


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس %d" % i} for i in range(1, 5)]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس %d" % i} for i in range(1, 3)]},
    ])
    reset()
    t = plus.now_local().date()

    # ---------- مفيش مراجعات
    over, week = plus.review_forecast()
    check("مفيش متأخر", over == 0, over)
    check("٧ أيام", len(week) == 7, week)
    text = plus.reviewweek_text()
    check("النص بيشرح", "مفيش مراجعات" in text, text[:150])

    # ---------- مراجعات: ٢ متأخرة، ٣ النهارده، ١ بكرة
    st = plus.load()
    st["items"] = {
        plus.key("fiqh", "درس 1"): {"done": (t - dt.timedelta(days=5)).isoformat(),
                                    "next": (t - dt.timedelta(days=2)).isoformat()},
        plus.key("fiqh", "درس 2"): {"done": (t - dt.timedelta(days=4)).isoformat(),
                                    "next": (t - dt.timedelta(days=1)).isoformat()},
        plus.key("fiqh", "درس 3"): {"done": t.isoformat(), "next": t.isoformat()},
        plus.key("alg", "درس 1"): {"done": t.isoformat(),
                                   "next": (t + dt.timedelta(days=1)).isoformat()},
        plus.key("alg", "درس 2"): {"done": t.isoformat(),
                                   "next": (t + dt.timedelta(days=9)).isoformat()},
    }
    plus.save(st)

    over, week = plus.review_forecast()
    check("متأخر ٢", over == 2, over)
    check("النهارده ١", week[0][1] == 1, week[0])
    check("بكرة ١", week[1][1] == 1, week[1])
    check("بعد ٩ أيام مش في الأسبوع", all(n == 0 for _d, n in week[2:]), week[2:])

    text = plus.reviewweek_text()
    check("النص فيه متأخر", "متأخر عليك" in text, text[:300])
    check("النص فيه النهارده", "النهارده" in text, text)
    check("النص فيه بكرة", "بكرة" in text, text)
    check("النص فيه الإجمالي", "4" in text, text)
    check("النص فيه بار", "█" in text or "—" in text, text)

    # ---------- مفيش متأخر بس فيه مستحق
    st = plus.load()
    for k in list(st["items"]):
        if st["items"][k].get("next", "") < t.isoformat():
            st["items"].pop(k)
    plus.save(st)
    text = plus.reviewweek_text()
    check("مفيش تحذير متأخر", "متأخر عليك" not in text, text[:200])

    # ---------- سلسلة التركيز
    cur, best = plus.focus_streak()
    check("مفيش سلسلة", cur == 0 and best == 0, (cur, best))
    text = plus.focusstreak_text()
    check("النص بيشرح", "لسه مفيش" in text, text[:150])

    st = plus.load()
    st["minutes_by_day"] = {
        t.isoformat(): 30,
        (t - dt.timedelta(days=1)).isoformat(): 15,
        (t - dt.timedelta(days=2)).isoformat(): 10,
        (t - dt.timedelta(days=3)).isoformat(): 5,     # أقل من الحد
        (t - dt.timedelta(days=4)).isoformat(): 40,
    }
    plus.save(st)
    cur, best = plus.focus_streak()
    check("السلسلة الحالية ٣", cur == 3, cur)
    check("أطول سلسلة ٣", best == 3, best)

    text = plus.focusstreak_text()
    check("النص فيه الحالية", "السلسلة الحالية" in text, text[:300])
    check("النص فيه أطول", "أطول سلسلة" in text, text)
    check("النص فيه مأمّنة", "مأمّنة" in text, text)
    check("النص فيه أفضل سلسلة", "أفضل سلسلة" in text or "فاضل" in text, text)

    # ---------- النهارده ناقص
    st = plus.load()
    st["minutes_by_day"][t.isoformat()] = 4
    plus.save(st)
    cur, best = plus.focus_streak()
    check("السلسلة بتبدأ من امبارح", cur == 2, cur)
    text = plus.focusstreak_text()
    check("النص بيحذر", "محتاج ١٠" in text or "١٠ دقايق" in text, text)

    # ---------- الأوامر
    res = plus.handle_command("/reviewweek")
    check("الأمر /reviewweek شغال", res is not None and res[0] and "مراجعة" in res[0],
          (res or [None])[0])
    res = plus.handle_command("/focusstreak")
    check("الأمر /focusstreak شغال", res is not None and res[0] and "سلسلة التركيز" in res[0],
          (res or [None])[0])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات مراجعة الأسبوع وسلسلة التركيز ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
