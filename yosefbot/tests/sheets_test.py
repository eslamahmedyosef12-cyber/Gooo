#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: ورقة الأسئلة /doubtsheet + ورقة الجدول /classsheet (البوت الخاص).

    python yosefbot/tests/sheets_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-sh-")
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

    # ورقة الأسئلة فاضية
    raw = plus.doubts_sheet_txt()
    check("بايتس", isinstance(raw, bytes), type(raw))
    body = raw.decode("utf-8")
    check("فيه العنوان", "ورقة أسئلتي للمدرس" in body, body[:200])
    check("فيه مفيش", "مفيش أسئلة مفتوحة" in body, body[:200])
    check("فيه عدد", "عدد الأسئلة: 0" in body, body[:200])

    # أسئلة
    plus.doubt_add("fiqh", "إزاي أحسب نصيب الأم؟")
    plus.doubt_add("alg", "إمتى أستخدم القانون العام؟")
    plus.doubt_add("fiqh", "إيه شروط صحة الوضوء؟")
    plus.doubt_done(1)

    body = plus.doubts_sheet_txt().decode("utf-8")
    check("عدد ٢", "عدد الأسئلة: 2" in body, body[:300])
    check("فيه الفقه", "الفقه" in body, body[:500])
    check("فيه الجبر", "الجبر" in body, body[:500])
    check("المقفول مش موجود", "نصيب الأم" not in body, body[:600])
    check("فيه ترقيم", "1)" in body and "2)" in body, body[:600])
    check("فيه التلميح", "/doubtdone" in body, body[-200:])

    # ترتيب بأقرب حصة
    today_d = plus.now_local().date()
    plus.class_add(plus.DAY_AR[today_d.weekday()], 1, "alg")
    body = plus.doubts_sheet_txt().decode("utf-8")
    check("فيه الحصة النهارده", "الحصة النهارده" in body, body[:600])
    check("فيه مفيش حصة", "مفيش حصة في الجدول" in body, body[:600])
    # الجبر (حصته النهارده) بيجي قبل الفقه (مفيش حصة)
    check("الترتيب", body.index("الجبر") < body.index("الفقه"), body[:600])

    # ورقة الجدول
    raw = plus.class_sheet_txt()
    body = raw.decode("utf-8")
    check("عنوان الجدول", "جدول حصصي" in body, body[:200])
    check("فيه الجبر", "الجبر" in body, body[:400])
    check("فيه الحصة", "الحصة 1" in body, body[:400])
    check("فيه الإجمالي", "حصة في الأسبوع" in body, body[-200:])

    plus.class_add(plus.DAY_AR[(today_d.weekday() + 1) % 7], 3, "fiqh")
    body = plus.class_sheet_txt().decode("utf-8")
    check("حصتين", "إجمالي: 2" in body, body[-200:])
    check("النهارده معلّم", "النهارده" in body, body[:600])

    # من الأوامر (المخرج التالت هو ملف)
    out = plus.handle_command("/doubtsheet")
    check("أمر doubtsheet", out and out[2] == "doubtsheet", (out or [None])[0])
    out = plus.handle_command("/classsheet")
    check("أمر classsheet", out and out[2] == "classsheet", (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه doubtsheet", "/doubtsheet" in h)
    check("الدليل فيه classsheet", "/classsheet" in h)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الورقات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
