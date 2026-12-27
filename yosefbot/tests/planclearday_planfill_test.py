#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: فرّغ يوم /planclearday + املأ خطتك /planfill (البوت الخاص).

    python yosefbot/tests/planclearday_planfill_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-pc-")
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
        {"k": "nahw", "n": "النحو", "items": [{"t": "المرفوعات"}]},
    ])
    today = plus.now_local().date()
    d1 = today.isoformat()
    d2 = (today + dt.timedelta(days=1)).isoformat()

    # ---------- تفريغ يوم
    ok, msg = plus.plan_clear_day("يوم غريب")
    check("يوم غلط", ok is False and "مش مفهوم" in msg, msg)
    ok, msg = plus.plan_clear_day("today")
    check("مفيش ملفات", ok is False and "مفيش ملفات" in msg, msg)

    st = plus.load()
    st["plan_assigned"] = {
        "fiqh::الوضوء": d1, "fiqh::الصلاة": d1, "nahw::المرفوعات": d2,
    }
    plus.save(st)
    plus.mark("fiqh", "الوضوء")

    ok, msg = plus.plan_clear_day("today")
    check("اتفضى", ok is True and "<b>1</b> ملف" in msg, msg)
    check("الخلاصان اتساب", "خلصان" in msg, msg)
    check("فيه التلميح", "/planundo" in msg, msg)
    st = plus.load()
    plan = st["plan_assigned"]
    check("الفاضل اتشال", "fiqh::الصلاة" not in plan, plan)
    check("الخلاصان موجود", plan.get("fiqh::الوضوء") == d1, plan)
    check("بكرة مكانه", plan.get("nahw::المرفوعات") == d2, plan)

    # الرجوع بيرجّعها
    ok, msg = plus.plan_undo()
    check("الرجوع شغال", ok is True, msg)
    st = plus.load()
    check("رجعت الخطة", st["plan_assigned"].get("fiqh::الصلاة") == d1, st["plan_assigned"])

    ok, msg = plus.plan_clear_day("today")
    check("تفريغ تاني", ok is True, msg)

    # ---------- ملء الأيام
    ok, msg = plus.plan_fill("x")
    check("مدة غلط", ok is False and "عدد الأيام" in msg, msg)
    ok, msg = plus.plan_fill("0")
    check("مدة صفر", ok is False and "من ١" in msg, msg)

    st = plus.load()
    st["plan_assigned"] = {}
    plus.save(st)
    st = plus.load()
    check("كلهم بره الخطة", not (st.get("plan_assigned") or {}), st.get("plan_assigned"))

    # امتحان بياخد يوم من الأيام
    st = plus.load()
    st["exams"] = {"fiqh": (today + dt.timedelta(days=2)).isoformat()}
    plus.save(st)

    ok, msg = plus.plan_fill("5")
    check("اتملى", ok is True and "اتحط" in msg, msg)
    st = plus.load()
    plan = st.get("plan_assigned") or {}
    check("٣ ملفات (الوضوء خلصان)", len(plan) == 3, plan)
    exam_day = (today + dt.timedelta(days=2)).isoformat()
    check("يوم الامتحان فاضي", exam_day not in set(plan.values()), plan)
    check("ملفين في اليوم", list(plan.values()).count(d1) == 2, plan)
    check("فيه التلميح", "/planundo" in msg, msg)

    ok, msg = plus.plan_fill("5")
    check("مفيش حاجة تتحط", ok is False and "كل ملفاتك" in msg, msg)

    # ملف جديد بره الخطة
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}, {"t": "الصلاة"},
                                              {"t": "الزكاة"}, {"t": "الحج"}]},
        {"k": "nahw", "n": "النحو", "items": [{"t": "المرفوعات"}]},
    ])
    ok, msg = plus.plan_fill("5")
    check("الملف الجديد اتحط", ok is True and "<b>1</b> ملف" in msg, msg)

    # ---------- من الأوامر
    out = plus.handle_command("/planclearday tomorrow")
    check("أمر planclearday", out and ("اتفضّى" in out[0] or "مفيش ملفات" in out[0]),
          (out or [None])[0])
    out = plus.handle_command("/املأ_خطتي 5")
    check("العربي املأ", out and ("اتحط" in out[0] or "كل ملفاتك" in out[0]),
          (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه planclearday", "/planclearday" in h, "")
    check("الدليل فيه planfill", "/planfill" in h, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات تفريغ-يوم وملء-الأيام ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
