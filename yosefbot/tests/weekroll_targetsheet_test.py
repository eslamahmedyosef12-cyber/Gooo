#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /weekroll (ترحيل الأسبوع) + /targetsheet (ورقة الأهداف) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-wrt-")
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
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}]},
    ])
    t = plus.now_local().date()

    # ---------- ١) مفيش خطة
    ok, msg = plus.week_roll(plus.load())
    check("مفيش خطة تترحل", ok is False, msg)

    # ---------- ٢) خطة فيها قديم وحاضر وجاي
    # الأسبوع بيبدأ السبت: لو النهارده سبت مفيش يوم فات في الأسبوع، فالترحيل بيتحسب على قد المتاح
    start = t - dt.timedelta(days=(t.weekday() - 5) % 7)
    past = start if start < t else None
    done_day = past if past else t
    st = plus.load()
    st["plan_assigned"] = {
        "fiqh::الصلاة": t.isoformat(),                            # فاضل → يترحل
        "fiqh::الزكاة": done_day.isoformat(),                     # خلص → يتساب
        "alg::المعادلات": (t + dt.timedelta(days=1)).isoformat(),  # جاي → ما يتلمسش
    }
    if past:
        st["plan_assigned"]["fiqh::الوضوء"] = past.isoformat()    # فاضل → يترحل
    st["items"] = {"fiqh::الزكاة": {"done": t.isoformat()}}
    plus.save(st)

    ok, msg = plus.week_roll(plus.load())
    check("الترحيل نجح", ok is True, msg)
    moved_want = 2 if past else 1
    check("الرسالة فيها العدد", "<b>%d</b>" % moved_want in msg, msg)
    check("الرسالة فيها الخلصان", "خلصان" in msg, msg)
    plan = plus.load()["plan_assigned"]
    if past:
        check("الوضوء اترحل ٧ أيام",
              plan["fiqh::الوضوء"] == (past + dt.timedelta(days=7)).isoformat(), plan)
    check("الصلاة اترحلت ٧ أيام",
          plan["fiqh::الصلاة"] == (t + dt.timedelta(days=7)).isoformat(), plan)
    check("الزكاة ما اتحركتش",
          plan["fiqh::الزكاة"] == done_day.isoformat(), plan)
    check("الجاي ما اتلمسش",
          plan["alg::المعادلات"] == (t + dt.timedelta(days=1)).isoformat(), plan)

    # ---------- ٣) مفيش حاجة فاضلة دلوقتي
    ok, msg = plus.week_roll(plus.load())
    check("تاني مرة مفيش ترحيل", ok is False, msg)

    # ---------- ٤) ورقة الأهداف
    txt = plus.target_sheet_txt(plus.load())
    check("من غير أهداف: رسالة", "مفيش أهداف" in txt, txt[:200])

    st = plus.load()
    st["targets"] = {"fiqh": 90, "alg": 75}
    st["grades"] = {
        "fiqh": [{"s": 80, "m": 100, "w": 1, "t": "اختبار", "d": t.isoformat()}],
        "alg": [{"s": 85, "m": 100, "w": 1, "t": "اختبار", "d": t.isoformat()}],
    }
    plus.save(st)
    txt = plus.target_sheet_txt(plus.load())
    check("الورقة فيها العنوان", "ورقة أهدافي" in txt, txt[:200])
    check("الفقه: فاضل ١٠", "فاضل 10.0" in txt, txt[:600])
    check("الفقه: علامة صفراء", "🟡" in txt, txt[:600])
    check("الجبر: وصلت الهدف", "وصلت الهدف" in txt, txt[:600])
    check("الجبر: علامة صح", "✅" in txt, txt[:600])
    check("الترتيب: الأبعد عن هدفه الأول", txt.index("الفقه") < txt.index("الجبر"), txt[:600])

    # ---------- ٥) مادة بهدف من غير درجات
    st = plus.load()
    st["grades"] = {"fiqh": [{"s": 80, "m": 100, "w": 1, "t": "اختبار", "d": t.isoformat()}]}
    plus.save(st)
    txt = plus.target_sheet_txt(plus.load())
    check("الجبر من غير درجات", "مفيش درجات مسجلة" in txt, txt[:600])

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
