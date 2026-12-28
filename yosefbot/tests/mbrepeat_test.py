#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: ورقة كتبك /booksheet + الغلطة المتكررة /mbrepeat (البوت الخاص).

    python yosefbot/tests/mbrepeat_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-mr-")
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

    # ورقة الكتب
    raw = plus.book_sheet_txt()
    check("بايتس", isinstance(raw, bytes), type(raw))
    check("فاضي", "مفيش كتب مسجلة" in raw.decode("utf-8"), raw.decode("utf-8")[:150])

    plus.book_add("fiqh", "الفقه الميسر", 120)
    plus.book_set_page(1, 30)
    body = plus.book_sheet_txt().decode("utf-8")
    check("فيه الاسم", "الفقه الميسر" in body, body[:300])
    check("فيه الصفحة", "30" in body and "120" in body, body[:400])
    check("فيه الفاضل", "90" in body, body[:400])
    check("فيه الإجمالي", "إجمالي الفاضل" in body, body[-200:])

    # الغلطات المتكررة
    t = plus.mb_repeat_text()
    check("مفيش غلطات", "مفيش غلطات متشابهة" in t, t[:200])

    st = plus.load()
    st["mistake_bank"] = [
        {"d": "2026-12-01", "sid": "alg", "what": "نسيت إشارة السالب في المعادلة", "why": "", "fixed": ""},
        {"d": "2026-12-05", "sid": "alg", "what": "نسيت إشارة السالب في المعادلة", "why": "", "fixed": ""},
        {"d": "2026-12-08", "sid": "alg", "what": "نسيت إشارة السالب في المعادلات", "why": "", "fixed": ""},
        {"d": "2026-12-09", "sid": "fiqh", "what": "غلطت في ترتيب أركان الوضوء", "why": "", "fixed": ""},
        {"d": "2026-12-10", "sid": "fiqh", "what": "نسيت غسل اليدين", "why": "", "fixed": ""},
    ]
    plus.save(st)

    groups = plus.mb_repeat_groups()
    check("مجموعة واحدة", len(groups) == 1, groups)
    check("فيها ٣", len(groups[0]) == 3, groups[0])

    t = plus.mb_repeat_text()
    check("فيه العنوان", "غلطات بتتكرر" in t, t[:200])
    check("فيه العدد", "3 مرة" in t, t[:400])
    check("فيه النص", "إشارة السالب" in t, t[:500])
    check("فيه العدد الكلي", "1" in t and "بتتكرر" in t, t[:600])

    # مجموعة تانية مختلفة
    st = plus.load()
    st["mistake_bank"].append({"d": "2026-12-11", "sid": "fiqh",
                               "what": "نسيت غسل اليدين جيدا", "why": "", "fixed": ""})
    plus.save(st)
    groups = plus.mb_repeat_groups()
    check("مجموعتين", len(groups) == 2, groups)

    # لما الكل اتقفل
    st = plus.load()
    for it in st["mistake_bank"]:
        it["fixed"] = "2026-12-12"
    plus.save(st)
    t = plus.mb_repeat_text()
    check("بيقول اتقفلت", "اتقفلت" in t, t[:400])

    # مفيش تشابه
    st = plus.load()
    st["mistake_bank"] = [
        {"d": "2026-12-01", "sid": "alg", "what": "نسيت إشارة السالب", "fixed": ""},
        {"d": "2026-12-02", "sid": "fiqh", "what": "غلطت في ترتيب الأركان", "fixed": ""},
    ]
    plus.save(st)
    check("مفيش تشابه", "مفيش غلطات متشابهة" in plus.mb_repeat_text())

    # من الأوامر
    out = plus.handle_command("/booksheet")
    check("أمر booksheet", out and out[2] == "booksheet", (out or [None])[0])
    out = plus.handle_command("/mbrepeat")
    check("أمر mbrepeat", out and "غلطات بتتكرر" in out[0], (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه booksheet", "/booksheet" in h)
    check("الدليل فيه mbrepeat", "/mbrepeat" in h)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الغلطة-المتكررة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
