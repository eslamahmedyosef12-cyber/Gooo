#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار إضافات تقرير الشهر: مقارنة بالشهر اللي فات + امتحانات + درجات + مواد مهملة.

    python yosefbot/tests/month_extra_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-mx-")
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


def reset():
    st = plus.load()
    st["items"] = {}
    st["grades"] = {}
    st["exam_results"] = {}
    st["minutes_by_day"] = {}
    plus.save(st)
    return plus.load()


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس %d" % i} for i in range(1, 5)]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس %d" % i} for i in range(1, 3)]},
    ])
    reset()

    now = plus.now_local().date()
    first = dt.date(now.year, now.month, 1)
    prev_day = (first - dt.timedelta(days=1)).isoformat()
    this_month = now.isoformat()

    # ---------- شهر فاضي: مفيش مقارنة ولا أرقام
    lines = plus.month_extra_lines()
    check("شهر فاضي مفيش مقارنة", not any("مقارنة" in x for x in lines), lines)
    check("شهر فاضي فيه هدف", any("هدف الشهر" in x for x in lines), lines)

    # ---------- الشهر ده فيه شغل، اللي فات فيه أقل
    st = plus.load()
    st["items"]["fiqh::درس 1"] = {"done": this_month}
    st["items"]["fiqh::درس 2"] = {"done": this_month}
    st["items"]["alg::درس 1"] = {"done": prev_day}
    st["minutes_by_day"] = {this_month: 60, prev_day: 100}
    st["exam_results"] = {"fiqh": [{"d": this_month, "s": 18, "m": 20},
                                   {"d": prev_day, "s": 5, "m": 20}]}
    st["grades"] = {"alg": [{"s": 15, "m": 20, "w": 1, "t": "شهري", "d": this_month},
                            {"s": 10, "m": 20, "w": 1, "t": "قديم", "d": prev_day}]}
    plus.save(st)

    lines = plus.month_extra_lines()
    text = "\n".join(lines)
    check("فيه مقارنة", "مقارنة بالشهر اللي فات" in text, text)
    check("ملفات الشهر ٢", "ملفات: 2" in text, text)
    check("زيادة ملف واحد", "⬆️ +1" in text, text)
    check("تركيز أقل", "⬇️ 40" in text, text)
    check("امتحان واحد الشهر ده", "امتحانات: 1" in text, text)
    check("متوسط ٩٠", "90%" in text, text)
    check("درجة واحدة الشهر ده", "درجات مسجلة: 1" in text, text)
    check("متوسط الدرجة ٧٥", "75%" in text, text)
    check("الجبر مهمل", "ولا ملف في" in text and "الجبر" in text, text)
    check("فيه وتيرة", "معدلك" in text or "بتخلص" in text, text)

    # ---------- التقرير الكامل بيضمهم
    full = plus.month_text()
    check("التقرير الكامل فيه المقارنة", "مقارنة بالشهر اللي فات" in full, full[:400])
    check("التقرير الكامل فيه اسم الشهر", plus.MONTHS_AR_SHORT[now.month - 1] in full, full[:120])
    check("التقرير الكامل فيه الإجمالي", "الإجمالي" in full, full[-200:])
    res = plus.handle_command("/month")
    check("الأمر /month شغال", res is not None and res[0] and "مقارنة" in res[0],
          (res or [None])[0])
    res_cb = plus.handle_callback("p:month")
    check("زرار تقرير الشهر شغال", res_cb is not None and res_cb[0], (res_cb or [None])[0])

    # ---------- أول شهر (مفيش اللي فات)
    st = plus.load()
    st["items"] = {"fiqh::درس 1": {"done": this_month}}
    st["minutes_by_day"] = {this_month: 30}
    st["exam_results"] = {}
    st["grades"] = {}
    plus.save(st)
    text = "\n".join(plus.month_extra_lines())
    check("مفيش مقارنة من غير شهر فات", "مقارنة" not in text, text)
    check("فيه معدل اليوم", "معدلك" in text or "بتخلص" in text, text)
    check("مفيش امتحانات مكتوبة", "امتحانات" not in text, text)

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات إضافات تقرير الشهر ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
