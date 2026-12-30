#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /kitall + /planfinish في البوت الخاص."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-bl-")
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

    # ---------- 1) الشنطة كلها
    ok, msg = plus.kit_done_all()
    check("اتعلّمت كلها", ok and "جاهز" in msg, msg)
    items = plus.kit_items(plus.load())
    check("كلها done", all(it["done"] for it in items), items[:3])
    again, msg2 = plus.kit_done_all()
    check("التاني بيقول خلاص", not again and "خلاص" in msg2, msg2)

    # ---------- 2) خلّص خطة النهاردة
    st = plus.load()
    st["plan_assigned"] = {"fiqh::الوضوء": t.isoformat(),
                           "fiqh::الصلاة": t.isoformat()}
    plus.save(st)

    day = plus.plan_on("today", plus.load())
    rows = (day or {}).get("rows") or []
    check("الخطة فيها ملفات", len(rows) >= 1, len(rows))

    ok2, msg3 = plus.plan_finish_day()
    check("اتخلّصت", ok2 and "خلّصت" in msg3, msg3)
    left = [r for r in (plus.plan_on("today", plus.load()) or {}).get("rows") or []
            if not r["done"]]
    check("مفيش فاضل", not left, left)
    again2, msg4 = plus.plan_finish_day()
    check("التاني بيقول كله خلص", not again2 and "كله خلص" in msg4, msg4)

    res = plus.handle_command("/kitall")
    check("أمر الشنطة شغال", bool(res and res[0]), res)
    res2 = plus.handle_command("/planfinish")
    check("أمر الخطة شغال", bool(res2 and res2[0]), res2)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات الشنطة وخطة النهاردة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
