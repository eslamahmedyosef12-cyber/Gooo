#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: تسجيل دقايق يدوي /logminutes + غلطة من السجل /mbfrommiss (البوت الخاص).

    python yosefbot/tests/logminutes_mbfrommiss_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-lm-")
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

    # ---------- logminutes
    ok, msg = plus.log_minutes("abc", st=plus.load())
    check("مش رقم", ok is False and "/logminutes" in msg, msg)
    ok, msg = plus.log_minutes("0", st=plus.load())
    check("صفر مرفوض", ok is False and "١" in msg, msg)
    ok, msg = plus.log_minutes("999", st=plus.load())
    check("٩٩٩ مرفوض", ok is False, msg)
    ok, msg = plus.log_minutes("30", "xyz", st=plus.load())
    check("مادة مش موجودة", ok is False and "مش موجودة" in msg, msg)
    ok, msg = plus.log_minutes("30", "fiqh::حاجة", st=plus.load())
    check("ملف مش موجود", ok is False and "مفيش ملف" in msg, msg)

    ok, msg = plus.log_minutes("30", st=plus.load())
    st = plus.load()
    check("اتسجلت", ok is True and int(st["minutes"]) == 30, st["minutes"])
    check("دقايق اليوم", int((st.get("minutes_by_day") or {}).get(plus.today()) or 0) == 30,
          st.get("minutes_by_day"))
    check("جلسة في السجل", len(st["sessions_log"]) == 1, st["sessions_log"])
    check("الرسالة فيها النهارده", "النهارده" in msg, msg)

    ok, msg = plus.log_minutes("45", "fiqh::الوضوء", st=plus.load())
    st = plus.load()
    check("اتسجلت على ملف", ok is True and int(st["minutes"]) == 75, st["minutes"])
    check("الملف في الجلسة",
          st["sessions_log"][-1]["item"] == plus.key("fiqh", "الوضوء"), st["sessions_log"][-1])
    check("دقايق اليوم ٧٥", int(st["minutes_by_day"][plus.today()]) == 75, st["minutes_by_day"])

    # ---------- mbfrommiss
    ok, msg = plus.mb_from_miss("1", 60, st=plus.load())
    check("مفيش غلطات", ok is False and "مفيش غلطات" in msg, msg)

    st = plus.load()
    st["misses"] = [
        {"d": plus.today(), "sid": "fiqh", "f": "الوضوء", "why": "نسيان"},
        {"d": plus.today(), "sid": "alg", "f": "المعادلات", "why": "غفلة"},
    ]
    plus.save(st)

    ok, msg = plus.mb_from_miss("x", 60, st=plus.load())
    check("رقم مش رقم", ok is False and "/mbfrommiss" in msg, msg)
    ok, msg = plus.mb_from_miss("9", 60, st=plus.load())
    check("رقم بره المدى", ok is False and "مفيش غلطة رقم 9" in msg, msg)

    ok, msg = plus.mb_from_miss("1", 60, st=plus.load())
    st = plus.load()
    check("اتحوّلت", ok is True, msg)
    bank = st.get("mistake_bank") or []
    check("دخلت البنك", len(bank) == 1, bank)
    check("الملف صح", bank[0]["what"] == "الوضوء", bank[0])
    check("السبب اتنقل", bank[0]["why"] == "نسيان", bank[0])
    check("مفتوحة", not bank[0].get("fixed"), bank[0])

    ok, msg = plus.mb_from_miss("2", 60, st=plus.load())
    st = plus.load()
    check("التانية اتحوّلت", ok is True and len(st["mistake_bank"]) == 2, st["mistake_bank"])

    # ---------- الأوامر موصولة
    res = plus.handle_command("/logminutes 20")
    check("أمر /logminutes شغال", bool(res) and bool(res[0]), (res or [""])[0][:80])
    res = plus.handle_command("/logminutes")
    check("أمر /logminutes من غير وسائط", bool(res) and "/logminutes" in res[0],
          (res or [""])[0][:120])
    res = plus.handle_command("/mbfrommiss 1")
    check("أمر /mbfrommiss شغال", bool(res) and bool(res[0]), (res or [""])[0][:80])
    res = plus.handle_command("/mbfrommiss")
    check("أمر /mbfrommiss من غير وسائط", bool(res) and "/mbfrommiss" in res[0],
          (res or [""])[0][:120])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات تسجيل الدقايق والغلطة من السجل ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
