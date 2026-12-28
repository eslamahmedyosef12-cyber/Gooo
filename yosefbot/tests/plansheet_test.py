#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: ورقة خطتك /plansheet + تاريخ صفحات كتابك /bookhistory (البوت الخاص).

    python yosefbot/tests/plansheet_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-ps-")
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

    # ورقة الخطة
    raw = plus.plan_sheet_txt()
    check("بايتس", isinstance(raw, bytes), type(raw))
    body = raw.decode("utf-8")
    check("فيه العنوان", "خطتي" in body, body[:150])
    check("فيه التاريخ", plus.today() in body, body[:200])
    check("فيه الإنجاز", "الإنجاز الكلي" in body, body[:250])
    check("فيه خطة النهارده", "خطة النهارده" in body, body[:400])
    check("فيه تشيك بوكس", "[ ]" in body, body[:600])

    # حصص بكرة
    import datetime as dt
    tomorrow = plus.now_local().date() + dt.timedelta(days=1)
    plus.class_add(plus.DAY_AR[tomorrow.weekday()], 2, "fiqh")
    body = plus.plan_sheet_txt().decode("utf-8")
    check("فيه حصص بكرة", "حصص بكرة" in body, body[:800])
    check("فيه اسم المادة", "الفقه" in body, body[:900])

    # تاريخ الكتاب
    plus.book_add("fiqh", "الفقه الميسر", 100)
    plus.book_set_page(1, 20)
    data, err = plus.book_history_rows(1)
    check("مفيش خطأ", err == "", err)
    check("سطر واحد", len(data["rows"]) == 1, data)

    plus.book_set_page(1, 50)
    data, _e = plus.book_history_rows(1)
    check("سطرين", len(data["rows"]) == 2, data)
    check("الصفحة الأخيرة ٥٠", data["rows"][-1]["page"] == 50, data["rows"])

    t = plus.book_history_text(1)
    check("فيه العنوان", "تاريخ" in t, t[:200])
    check("فيه الصفحات", "50" in t, t[:400])
    check("فيه التغير", "+30" in t, t[:500])
    check("فيه المتوسط", "متوسط" in t, t[:600])

    check("كتاب غلط", "مفيش كتاب رقم 9" in plus.book_history_text(9))
    check("رقم مش رقم", "اكتب رقم الكتاب" in plus.book_history_text("س"))

    # من الأوامر
    out = plus.handle_command("/plansheet")
    check("أمر plansheet", out and out[2] == "plansheet", (out or [None])[0])
    out = plus.handle_command("/bookhistory 1")
    check("أمر bookhistory", out and "تاريخ" in out[0], (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه plansheet", "/plansheet" in h)
    check("الدليل فيه bookhistory", "/bookhistory" in h)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات ورقة-الخطة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
