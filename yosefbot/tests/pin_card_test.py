#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار تثبيت المواد وكارت المادة الكامل (البوت الخاص).

    python yosefbot/tests/pin_card_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-pin-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس ١"}, {"t": "درس ٢"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس ١"}]},
        {"k": "trig", "n": "المثلثات", "items": [{"t": "درس ١"}]},
    ])

    order = [s["k"] for s in plus.visible_sections()]
    check("الترتيب الافتراضي", order == ["fiqh", "alg", "trig"], order)
    check("مفيش تثبيت", plus.subject_pinned("trig") is False)
    check("تثبيت مادة", plus.toggle_pin("trig") is True)
    check("المادة مثبتة", plus.subject_pinned("trig") is True)
    order = [s["k"] for s in plus.visible_sections()]
    check("المثبتة بقت الأول", order[0] == "trig", order)
    check("الباقي زي ما هو", order[1:] == ["fiqh", "alg"], order)
    check("إلغاء التثبيت", plus.toggle_pin("trig") is False)
    order = [s["k"] for s in plus.visible_sections()]
    check("رجعت مكانها", order == ["fiqh", "alg", "trig"], order)

    # كارت المادة
    plus.mark("fiqh", "درس ١")
    plus.add_grade("fiqh", "18/20", "الشفوي")
    plus.set_target("fiqh", "90")
    plus.add_quick_note("fiqh", "راجع باب المواريث")
    plus.toggle_pin("fiqh")
    txt = plus.subject_summary_text("fiqh")
    check("الكارت فيه الدرجات", "درجاتي" in txt and "90" in txt, txt[:200])
    check("الكارت فيه الهدف", "هدفي" in txt, txt)
    check("الكارت فيه التثبيت", "مثبتة" in txt, txt)
    check("الكارت فيه الملاحظات", "ملاحظات سريعة" in txt, txt)
    check("الكارت فيه التقدم", "%" in txt, txt[:80])

    res = plus.handle_callback("p:pin:alg")
    check("زر التثبيت", res is not None and "اتثبتت" in res[0], res[0][:40] if res else None)
    check("الجبر اتثبت", plus.subject_pinned("alg") is True)
    res = plus.handle_callback("p:pin:nope")
    check("مادة غلط", res is not None and "مش موجودة" in res[0], res[0][:40] if res else None)
    kb = plus.pref_kb("alg")
    datas = [b["callback_data"] for row in kb["inline_keyboard"] for b in row]
    check("زر التثبيت في التخصيص", "p:pin:alg" in datas, datas)

    print("\n%d فشل" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
