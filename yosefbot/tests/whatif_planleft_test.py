#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار «لو جبت كذا» /whatif ومتأخرات الخطة /planleft (البوت الخاص).

    python yosefbot/tests/whatif_planleft_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-wi-")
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
    st["targets"] = {}
    st["plan_assigned"] = {}
    plus.save(st)
    return plus.load()


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس %d" % i} for i in range(1, 4)]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس %d" % i} for i in range(1, 3)]},
    ])
    reset()

    # ---------- لو جبت كذا: مادة مش موجودة / درجة غلط
    check("مادة مش موجودة", plus.whatif("nope", 50) is None)
    check("درجة سالبة مرفوضة", plus.whatif("fiqh", -5) is None)
    check("درجة فوق ١٠٠ مرفوضة", plus.whatif("fiqh", 120) is None)
    text = plus.whatif_text("fiqh", "abc")
    check("النص بيشرح الصيغة", "/whatif" in text, text[:120])

    # ---------- من غير درجات
    res = plus.whatif("fiqh", 80)
    check("مفيش نسبة قديمة", res["old"] is None, res)
    check("النسبة الجديدة ٨٠", int(round(res["new"])) == 80, res)
    text = plus.whatif_text("fiqh", 80)
    check("النص بيقول مفيش درجات", "مفيش درجات" in text, text[:150])

    # ---------- بدرجات: ١٥/٢٠ و ١٠/٢٠
    plus.add_grade("fiqh", "15/20")
    plus.add_grade("fiqh", "10/20")
    res = plus.whatif("fiqh", 100)   # لو جبت ١٠٠٪ في الامتحان الجاي
    check("القديمة ٦٢٪", int(round(res["old"])) == 62, res)
    # (0.75+0.5+1.0)/3 = 75%
    check("الجديدة ٧٥٪", int(round(res["new"])) == 75, res)
    text = plus.whatif_text("fiqh", 100)
    check("النص فيه النسبة القديمة", "62%" in text, text[:300])
    check("النص فيه الجديدة", "75%" in text, text)
    check("النص فيه سهم طالع", "⬆️" in text, text)

    # ---------- درجة ضعيفة تنزّل
    res = plus.whatif("fiqh", 0)
    check("الجديدة أقل", int(round(res["new"])) < int(round(res["old"])), res)
    check("النص فيه سهم نازل", "⬇️" in plus.whatif_text("fiqh", 0))

    # ---------- الهدف
    plus.set_target("fiqh", "85")
    text = plus.whatif_text("fiqh", 95)
    check("النص فيه الهدف", "85%" in text, text)
    check("بيقول هدفك اتحقق", "هدفك" in text, text)

    # ---------- لوحة من غير أرقام
    text = plus.whatif_text()
    check("اللوحة فيها المادة", "الفقه" in text, text[:300])
    check("اللوحة فيها محتاج", "محتاج" in text, text)
    check("اللوحة بتوجه لأمر", "/whatif" in text, text)

    # ---------- متأخرات الخطة
    rows = plus.plan_left()
    check("مفيش متأخرات", rows == [], rows)
    text = plus.plan_left_text()
    check("النص بيقول مفيش", "مفيش حاجة متأخرة" in text, text[:150])

    today = plus.now_local().date()
    old_day = (today - dt.timedelta(days=4)).isoformat()
    st = plus.load()
    st["plan_assigned"] = {"fiqh::درس 1": old_day,
                           "fiqh::درس 2": today.isoformat(),
                           "alg::درس 1": old_day}
    st["items"]["alg::درس 1"] = {"done": today.isoformat()}   # اتعمل → مش متأخر
    plus.save(st)

    rows = plus.plan_left()
    check("متأخرين اتنين", len(rows) == 2, rows)
    check("الأقدم الأول", rows[0]["title"] == "درس 1" and rows[0]["age"] == 4, rows[0])
    check("اللي اتعمل مش موجود", all(r["title"] != "درس 1" or r["sid"] != "alg" for r in rows), rows)

    text = plus.plan_left_text()
    check("النص فيه الدرس", "درس 1" in text, text[:300])
    check("النص فيه من ٤ يوم", "من 4 يوم" in text, text)
    check("النص فيه النهارده", "النهارده" in text, text)
    check("النص فيه أقدم واحدة", "أقدم واحدة" in text, text)

    # ---------- الأمر شغال
    res = plus.handle_command("/whatif")
    check("الأمر /whatif شغال", res is not None and res[0] and "لو جبت" in res[0],
          (res or [None])[0])
    res = plus.handle_command("/whatif fiqh 18")
    check("الأمر بدرجة شغال", res is not None and res[0] and "18%" in res[0],
          (res or [None])[0])
    res = plus.handle_command("/planleft")
    check("الأمر /planleft شغال", res is not None and res[0] and "خططت" in res[0],
          (res or [None])[0])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات «لو جبت كذا» ومتأخرات الخطة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
