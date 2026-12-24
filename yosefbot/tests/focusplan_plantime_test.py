#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار خطة تركيز الأسبوع /focusplan وخطة النهارده بالوقت /plantime (البوت الخاص).

    python yosefbot/tests/focusplan_plantime_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-fp-")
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
    st["focus_goal_week"] = 0
    st["minutes_by_day"] = {}
    st["sessions_log"] = []
    plus.save(st)
    return plus.load()


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس %d" % i} for i in range(1, 4)]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس %d" % i} for i in range(1, 3)]},
    ])
    reset()

    # ---------- من غير هدف
    d = plus.focus_plan()
    check("مفيش هدف", d["goal"] == 0, d)
    text = plus.focus_plan_text()
    check("النص بيشرح التحديد", "/wgoal" in text, text[:150])

    # ---------- هدف ٣٠٠ والمنفذ ١٠٠
    plus.set_week_focus_goal(300)
    st = plus.load()
    today = plus.now_local().date().isoformat()
    st["minutes_by_day"] = {today: 100}
    plus.save(st)

    d = plus.focus_plan()
    check("الهدف ٣٠٠", d["goal"] == 300, d)
    check("المنفذ ١٠٠", d["done"] == 100, d)
    check("الفاضل ٢٠٠", d["need"] == 200, d)
    check("أيام باقية ١-٧", 1 <= d["left_days"] <= 7, d["left_days"])
    check("النهارده ١٠٠", d["today"] == 100, d)

    text = plus.focus_plan_text()
    check("النص فيه النسبة", "%" in text and "100" in text, text)
    check("النص فيه الفاضل", "فاضل" in text, text)
    check("النص فيه ٢٠٠", "200" in text, text)
    check("النص فيه المطلوب يوميًا", "كل يوم" in text, text)
    check("النص فيه النهارده", "النهارده" in text, text)
    check("النص فيه بار", "█" in text, text)

    # ---------- الهدف خلص
    st = plus.load()
    st["minutes_by_day"] = {today: 320}
    plus.save(st)
    text = plus.focus_plan_text()
    check("النص بيقول خلص", "خلص" in text, text)
    check("مفيش فاضل", "فاضل" not in text, text)

    # ---------- خطة النهارده بالوقت
    reset()
    st = plus.load()
    for sid, _idx, item in plus.all_items():
        st["items"][plus.key(sid, item.get("t"))] = {"done": plus.today()}
    plus.save(st)
    text = plus.plan_time_text()
    check("خطة فاضية بتشرح", "مفيش حاجة في الخطة" in text, text[:150])
    reset()

    st = plus.load()
    st["sessions_log"] = [{"ts": today + "T10:00:00", "min": 30, "item": "درس 1"},
                          {"ts": today + "T11:00:00", "min": 30, "item": "درس 2"}]
    plus.save(st)
    check("متوسط الجلسة ٣٠", plus._avg_minutes_for("fiqh", plus.load()) == 30,
          plus._avg_minutes_for("fiqh", plus.load()))

    text = plus.plan_time_text()
    check("النص فيه الإجمالي", "الإجمالي المتوقع" in text, text[:300])
    check("النص فيه دقيقة", "دقيقة" in text, text)
    check("النص فيه لو بدأت دلوقتي", "لو بدأت دلوقتي" in text, text)
    items = plus.plan_items(3, plus.load())
    check("فيه ملفات في الخطة", len(items) >= 1, items)
    if items:
        check("النص فيه أول ملف", plus._clip(items[0][2], 20) in text, text)

    # ---------- من غير سجل جلسات → الافتراضي ٢٠
    reset()
    check("الافتراضي ٢٠", plus._avg_minutes_for("fiqh", plus.load()) == 20,
          plus._avg_minutes_for("fiqh", plus.load()))

    # ---------- الأوامر
    res = plus.handle_command("/focusplan")
    check("الأمر /focusplan شغال", res is not None and res[0] and "خطة تركيز" in res[0],
          (res or [None])[0])
    res = plus.handle_command("/plantime")
    check("الأمر /plantime شغال", res is not None and res[0] and "بالوقت" in res[0],
          (res or [None])[0])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات خطة التركيز وخطة الوقت ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
