#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /confmiss (ثقة ضعيفة + غلطات) في البوت الخاص."""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-cm-")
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

    t = plus.conf_miss_text()
    check("فاضي", "مفيش مادة ثقتك فيها ضعيفة" in t, t[:200])

    plus.set_subject_conf("fiqh", 1)
    plus.set_subject_conf("alg", 4)
    t = plus.conf_miss_text()
    check("الفقه بس", "الفقه" in t and "الجبر" not in t, t[:400])
    check("مفيش غلطات لسه", "مفيش غلطات مسجلة" in t, t[:400])

    plus.add_miss("fiqh", "نسيان", "الوضوء")
    plus.add_miss("fiqh", "غفلة", "الصلاة")
    t = plus.conf_miss_text()
    check("فيه عدد الغلطات", "2</b> غلطة" in t, t[:500])
    check("فيه أوامر", "/sprint fiqh" in t and "/missplan fiqh" in t, t[:500])

    rows = plus.conf_miss_rows()
    check("صف واحد", len(rows) == 1 and rows[0]["sid"] == "fiqh", rows)
    check("العدد صح", rows[0]["misses"] == 2, rows[0])

    res = plus.handle_command("/confmiss")
    check("الأمر شغال", res and "ثقة ضعيفة" in res[0], (res or [""])[0][:150])

    # بنك الغلطات
    plus.add_mistake_item("fiqh", "غلطة في الوضوء", "نسيان") if hasattr(plus, "add_mistake_item") else None
    st = plus.load()
    st.setdefault("mistake_bank", []).append({"d": plus.today(), "sid": "fiqh",
                                              "what": "غلطة", "why": "نسيان", "fixed": ""})
    plus.save(st)
    t = plus.conf_miss_text()
    check("فيه بنك الغلطات", "بنك الغلطات" in t, t[:600])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الثقة والغلطات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
