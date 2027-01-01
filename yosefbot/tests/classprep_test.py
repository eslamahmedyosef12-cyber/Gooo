#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: تحضير الحصص /classprep + خطة صفحات الكتاب /bookplan (البوت الخاص).

    python yosefbot/tests/classprep_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-cp-")
os.environ["DATA_DIR"] = TMP
os.environ["YOSEF_BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["OWNER_ID"] = "7664967160"
os.environ["RATE_MAX"] = "100000"

import plus  # noqa: E402

FAILS = []
FUT = (plus.now_local().date() + dt.timedelta(days=7)).isoformat()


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

    today_d = plus.now_local().date()
    tomorrow = today_d + dt.timedelta(days=1)

    # فاضي
    t = plus.class_prep_text()
    check("مفيش حصص بكرة", "مفيش حصص مسجلة بكرة" in t, t[:200])

    # حصص بكرة: مادة ناقصة وحدة كاملة
    plus.class_add(plus.DAY_AR[tomorrow.weekday()], 1, "fiqh")
    plus.class_add(plus.DAY_AR[tomorrow.weekday()], 2, "alg")

    # خلّص الجبر
    st = plus.load()
    st["items"]["alg::المعادلات"] = {"done": plus.today(), "reviews": 0, "next": "", "saved": False}
    plus.save(st)

    # سؤال مفتوح في الفقه
    plus.doubt_add("fiqh", "إزاي أحسب نصيب الأم؟")

    rows = plus.class_prep_rows(tomorrow)
    check("حصتين", len(rows) == 2, rows)
    check("مرتب بالحصة", [r["p"] for r in rows] == [1, 2], rows)
    fiqh = [r for r in rows if r["sid"] == "fiqh"][0]
    alg = [r for r in rows if r["sid"] == "alg"][0]
    check("الفقه فاضل ملفين", fiqh["left"] == 2, fiqh)
    check("الفقه سؤال واحد", fiqh["doubts"] == 1, fiqh)
    check("الجبر جاهز", alg["left"] == 0 and alg["doubts"] == 0, alg)

    t = plus.class_prep_text()
    check("عنوان بكرة", "تحضير حصص بكرة" in t, t[:200])
    check("فيه الفقه", "الفقه" in t, t[:400])
    check("فيه الجاهز", "جاهز ✅" in t, t[:400])
    check("فيه الفاضل", "فاضل 2 ملف" in t, t[:400])
    check("فيه الأسئلة", "سؤال للمدرس" in t, t[:400])
    check("فيه العدد", "1" in t and "من 2 حصة" in t, t[:500])

    # النهارده
    plus.class_add(plus.DAY_AR[today_d.weekday()], 3, "alg")
    t = plus.class_prep_text("today")
    check("عنوان النهارده", "تحضير حصص النهارده" in t, t[:200])
    check("فيه حصة النهارده", "الحصة 3" in t, t[:400])

    # مفيش حصص بكرة بعد المسح
    for i in range(len(plus.class_rows()), 0, -1):
        plus.class_del(i)
    check("اتفضى", "مفيش حصص مسجلة بكرة" in plus.class_prep_text())

    # خطة صفحات الكتاب
    plus.book_add("fiqh", "الفقه الميسر", 120)
    ok, msg = plus.book_set_page(1, 30)
    check("صفحة اتحددت", ok, msg)

    t = plus.book_plan_text(1, (today_d + dt.timedelta(days=9)).isoformat())
    check("فيه الفاضل", "90" in t, t[:300])
    check("فيه المطلوب في اليوم", "صفحة في اليوم" in t, t[:400])
    check("فيه المقارنة", "سرعتك" in t, t[:500])

    check("كتاب غلط", "مفيش كتاب رقم 9" in plus.book_plan_text(9, FUT))
    check("تاريخ غلط", "اكتب التاريخ" in plus.book_plan_text(1, "بكرة"))
    check("تاريخ فات", "عدّى خلاص" in plus.book_plan_text(1, (today_d - dt.timedelta(days=2)).isoformat()))
    check("رقم مش رقم", "اكتب رقم الكتاب" in plus.book_plan_text("س", FUT))

    # كتاب خلص
    plus.book_set_page(1, 120)
    check("خلص", "خلص خلاص" in plus.book_plan_text(1, FUT))

    # من الأوامر
    out = plus.handle_command("/classprep")
    check("أمر classprep", out and "تحضير حصص" in out[0], (out or [None])[0])
    out = plus.handle_command("/bookplan 1 " + FUT)
    check("أمر bookplan", out and "خلص خلاص" in out[0], (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه classprep", "/classprep" in h)
    check("الدليل فيه bookplan", "/bookplan" in h)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات تحضير-الحصص ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
