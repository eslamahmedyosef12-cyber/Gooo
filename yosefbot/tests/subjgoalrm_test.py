#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /subjgoalrm (مسح هدف وقت مادة) + /planpinall (تثبيت خطة النهارده)."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-sgr-")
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
    t = plus.now_local().date()
    ds = t.isoformat()

    # ---------- ١) مفيش هدف
    bad, _ = plus.subj_goal_clear("fiqh", plus.load())
    check("مفيش هدف", not bad)
    bad2, _ = plus.subj_goal_clear("xxx", plus.load())
    check("مادة غلط", not bad2)

    # ---------- ٢) مسح الهدف
    plus.subj_goal_set("fiqh", 120, plus.load())
    plus.subj_goal_set("alg", 60, plus.load())
    ok, msg = plus.subj_goal_clear("fiqh", plus.load())
    check("اتمسح", ok, msg)
    st = plus.load()
    check("الفقه اتشال", "fiqh" not in st["subj_goal"], st["subj_goal"])
    check("الجبر لسه", st["subj_goal"].get("alg") == 60, st["subj_goal"])

    # ---------- ٣) تثبيت خطة النهارده
    n = plus.plan_pin_today(plus.load())
    check("مفيش خطة النهارده", n == 0, n)
    txt = plus.plan_pin_today_text(plus.load())
    check("النص فيه planauto", "/planauto" in txt, txt[:250])

    st = plus.load()
    st["plan_assigned"] = {
        plus.key("fiqh", "الوضوء"): ds,
        plus.key("fiqh", "الصلاة"): ds,
        plus.key("alg", "المعادلات"): (t + dt.timedelta(days=3)).isoformat(),
    }
    plus.save(st)

    txt = plus.plan_pin_today_text(plus.load())
    check("النص فيه ملفين", "<b>2</b>" in txt, txt[:300])
    check("النص فيه الأمر", "/planpinall" in txt, txt[:400])

    n2 = plus.plan_pin_today(plus.load())
    check("اتثبتوا ٢", n2 == 2, n2)
    st = plus.load()
    check("الوضوء مثبت", plus.key("fiqh", "الوضوء") in st["plan_pin"], st["plan_pin"])
    check("الصلاة مثبتة", plus.key("fiqh", "الصلاة") in st["plan_pin"], st["plan_pin"])
    check("الجبر مش مثبت", plus.key("alg", "المعادلات") not in st["plan_pin"], st["plan_pin"])

    n3 = plus.plan_pin_today(plus.load())
    check("تاني مرة مفيش جديد", n3 == 0, n3)
    txt = plus.plan_pin_today_text(plus.load())
    check("النص فيه كلهم مثبتين", "كلهم مثبتين" in txt, txt[:400])

    # ---------- ٤) الأوامر شغالة
    res = plus.handle_command("/subjgoalrm alg")
    check("أمر مسح الهدف شغال", bool(res and res[0]), res)
    res2 = plus.handle_command("/planpinall")
    check("أمر التثبيت شغال", bool(res2 and res2[0]), res2)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات مسح هدف المادة وتثبيت خطة اليوم ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
