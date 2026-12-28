#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: سطر الثقة في خطة النهارده + /confclear (البوت الخاص)."""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-cc-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}]},
    ])

    t = plus.plan_text()
    check("مفيش سطر ثقة", "أضعف ثقة" not in t, t[:400])

    plus.set_subject_conf("fiqh", 1)
    t = plus.plan_text()
    check("فيه سطر الثقة", "أضعف ثقة" in t and "الفقه" in t, t[:600])
    check("فيه سبرنت", "/sprint fiqh" in t, t[:600])

    # تأكيد المسح
    res = plus.handle_command("/confclear")
    check("طلب تأكيد", res and "متأكد" in res[0], (res or [""])[0][:150])
    check("لسه موجود", len(plus.conf_rows_sub()) == 1, plus.conf_rows_sub())

    res = plus.handle_command("/confclear yes")
    check("اتمسح", res and "اتمسحت" in res[0], (res or [""])[0][:200])
    check("فاضي", not plus.conf_rows_sub(), plus.conf_rows_sub())
    check("التاريخ لسه", len(plus.load().get("conf_hist") or []) == 1,
          plus.load().get("conf_hist"))

    res = plus.handle_command("/confclear yes")
    check("مسح تاني", res and "مفيش تقييمات" in res[0], (res or [""])[0][:150])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات سطر الثقة والمسح ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
