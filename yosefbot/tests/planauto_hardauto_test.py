#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: خطة تلقائية /planauto + تعليم الصعب من الغلطات /hardauto (البوت الخاص).

    python yosefbot/tests/planauto_hardauto_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-pa-")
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
    today = plus.now_local().date()

    # ---------- planauto
    ok, msg = plus.plan_auto("abc", st=plus.load())
    check("أيام مش رقم", ok is False and "/planauto" in msg, msg)
    ok, msg = plus.plan_auto("0", st=plus.load())
    check("صفر مرفوض", ok is False and "١" in msg, msg)

    ok, msg = plus.plan_auto("10", st=plus.load())
    st = plus.load()
    check("التوزيع نجح", ok is True, msg)
    check("٤ ملفات اتخططلوا", len(st["plan_assigned"]) == 4, st["plan_assigned"])
    check("كل ملف له يوم", all(st["plan_assigned"].get(plus.key(s, t))
                              for s, t in (("fiqh", "الوضوء"), ("fiqh", "الصلاة"),
                                           ("fiqh", "الزكاة"), ("alg", "المعادلات"))),
          st["plan_assigned"])
    days = set(st["plan_assigned"].values())
    check("مش كلهم في نفس اليوم", len(days) > 1, days)

    # امتحان قريب ياخد الأولوية
    st = plus.load()
    st["plan_assigned"] = {}
    plus.save(st)
    plus.set_exam("alg", (today + dt.timedelta(days=2)).isoformat())
    ok, msg = plus.plan_auto("10", st=plus.load())
    st = plus.load()
    check("اتخطط تاني", ok is True, msg)
    alg_day = st["plan_assigned"].get(plus.key("alg", "المعادلات"))
    check("ملف الجبر في أقرب يوم", alg_day is not None, st["plan_assigned"])
    check("ملف الجبر قبل نهاية الأيام", alg_day <= (today + dt.timedelta(days=2)).isoformat(),
          (alg_day, msg))

    # كله خلص
    plus.mark("fiqh", "الوضوء")
    plus.mark("fiqh", "الصلاة")
    plus.mark("fiqh", "الزكاة")
    plus.mark("alg", "المعادلات")
    ok, msg = plus.plan_auto("5", st=plus.load())
    check("كله خلص", ok is False and "كل حاجة خلصت" in msg, msg)

    # ---------- hardauto
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}, {"t": "الصلاة"}]},
    ])
    ok, msg = plus.hard_from_misses(st=plus.load())
    check("مفيش غلطات", ok is False and "مفيش ملف" in msg, msg)

    st = plus.load()
    st["misses"] = [
        {"d": plus.today(), "sid": "fiqh", "f": "الوضوء", "why": "نسيان"},
        {"d": plus.today(), "sid": "fiqh", "f": "الوضوء", "why": "نسيان"},
        {"d": plus.today(), "sid": "fiqh", "f": "الصلاة", "why": "غفلة"},
    ]
    plus.save(st)

    ok, msg = plus.hard_from_misses(st=plus.load())
    check("محتاج تأكيد", ok is False and "الوضوء" in msg, msg)
    st = plus.load()
    check("ما علّمش قبل التأكيد", not plus.is_hard("fiqh", "الوضوء", st), st["items"])

    ok, msg = plus.hard_from_misses(60, "yes", st=plus.load())
    st = plus.load()
    check("اتعلّم", ok is True and plus.is_hard("fiqh", "الوضوء", st), msg)
    check("الملف اللي غلطة واحدة ما اتعلّمش", not plus.is_hard("fiqh", "الصلاة", st), st["items"])
    check("الرسالة فيها العدد", "1" in msg, msg)

    ok, msg = plus.hard_from_misses(60, "yes", st=plus.load())
    check("مش بيتعلم مرتين", ok is False and "خلاص" in msg, msg)

    # ---------- الأوامر موصولة
    res = plus.handle_command("/planauto 5")
    check("أمر /planauto شغال", bool(res) and bool(res[0]), (res or [""])[0][:80])
    res = plus.handle_command("/hardauto")
    check("أمر /hardauto شغال", bool(res) and bool(res[0]), (res or [""])[0][:80])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الخطة التلقائية وتعليم الصعب ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
