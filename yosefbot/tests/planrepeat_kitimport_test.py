#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /planrepeat (مراجعة اللي خلّصته) + /kitimport (شنطة دفعة) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-repeat-")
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
    t = plus.now_local().date()

    # ---------- ١) مفيش حاجة خلصت
    ok, msg = plus.plan_repeat(plus.load())
    check("مفيش ملفات خلصت", ok is False, msg)

    # ---------- ٢) ملفات خلصت في أيام مختلفة
    st = plus.load()
    st["items"] = {
        "fiqh::الوضوء": {"done": t.isoformat()},
        "fiqh::الصلاة": {"done": (t - dt.timedelta(days=2)).isoformat()},
        "fiqh::الزكاة": {"done": (t - dt.timedelta(days=20)).isoformat()},  # قديم
        "fiqh::الوضوء2": {},
    }
    st["plan_assigned"] = {}
    plus.save(st)
    ok, msg = plus.plan_repeat(plus.load(), days=7, gap=7)
    check("المراجعة اتظبطت", ok is True, msg)
    check("الرسالة فيها ٢", "<b>2</b>" in msg, msg)
    st = plus.load()
    plan = st["plan_assigned"]
    check("الوضوء بعد أسبوع", plan.get("fiqh::الوضوء") == (t + dt.timedelta(days=7)).isoformat(), plan)
    check("الصلاة بعد ٩ أيام",
          plan.get("fiqh::الصلاة") == (t + dt.timedelta(days=5)).isoformat(), plan)
    check("القديم ما دخلش", "fiqh::الزكاة" not in plan, plan)
    check("اللي مش خلص ما دخلش", "fiqh::الوضوء2" not in plan, plan)

    # ---------- ٣) تشغيلها تاني مش بيكرر
    ok, msg = plus.plan_repeat(plus.load(), days=7, gap=7)
    check("التاني بيرجّع مستني", ok is True, msg)
    check("الرسالة فيها كان مستني", "كان مستني" in msg, msg)
    check("الخطة ما اتغيرتش", len(plus.load()["plan_assigned"]) == 2,
          plus.load()["plan_assigned"])

    # ---------- ٤) شنطة الامتحان دفعة واحدة
    ok, msg = plus.kit_import("", plus.load())
    check("نص فاضي مرفوض", ok is False, msg)
    ok, msg = plus.kit_import("كوباية شاي | ساعة يد | منديل", plus.load())
    check("الشنطة اتحدّثت", ok is True, msg)
    check("الرسالة فيها ٣", "<b>3</b>" in msg, msg)
    items = [it["t"] for it in plus.kit_items(plus.load())]
    check("الحاجات اتضافت", all(x in items for x in ("كوباية شاي", "ساعة يد", "منديل")), items)
    check("الحاجات مش متعلّمة", not any(it["done"] for it in plus.kit_items(plus.load())
                                        if it["t"] == "كوباية شاي"), plus.kit_items(plus.load()))

    ok, msg = plus.kit_import("كوباية شاي | ساعة يد", plus.load())
    check("كله موجود مرفوض", ok is False, msg)
    ok, msg = plus.kit_import("كوباية شاي | مقلمة", plus.load())
    check("المختلط بيضيف الجديد", ok is True and "<b>1</b>" in msg, msg)
    items = [it["t"] for it in plus.kit_items(plus.load())]
    check("مقلمة اتضافت", "مقلمة" in items, items)

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
