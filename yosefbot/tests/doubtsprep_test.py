#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: أسئلتك قبل الحصة /doubtsprep + مواد مهملة /classgap (البوت الخاص).

    python yosefbot/tests/doubtsprep_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-dp-")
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
        {"k": "eng", "n": "الإنجليزي", "items": [{"t": "الوحدة ١"}]},
    ])

    today_d = plus.now_local().date()

    # فاضي
    check("مفيش أسئلة", "مفيش أسئلة مفتوحة" in plus.doubts_prep_text())

    # مفيش جدول
    plus.doubt_add("fiqh", "إزاي أحسب نصيب الأم؟")
    t = plus.doubts_prep_text()
    check("مفيش حصة", "مفيش حصة في جدولك" in t, t[:400])
    check("فيه التلميح للجدول", "ضيف جدولك" in t, t[:600])

    # جدول: الفقه بكرة، الجبر النهارده
    tomorrow = today_d + dt.timedelta(days=1)
    plus.class_add(plus.DAY_AR[tomorrow.weekday()], 1, "fiqh")
    plus.class_add(plus.DAY_AR[today_d.weekday()], 3, "alg")
    plus.doubt_add("alg", "إمتى أستخدم القانون العام؟")

    check("أقرب حصة الفقه بكرة", plus.next_class_day("fiqh") == 1,
          plus.next_class_day("fiqh"))
    check("أقرب حصة الجبر النهارده", plus.next_class_day("alg") == 0,
          plus.next_class_day("alg"))
    check("مادة من غير جدول", plus.next_class_day("eng") is None,
          plus.next_class_day("eng"))

    rows = plus.doubts_prep_rows()
    check("سؤالين", len(rows) == 2, rows)
    check("الأقرب الأول", rows[0]["sid"] == "alg", rows)
    check("التاني الفقه", rows[1]["sid"] == "fiqh", rows)

    t = plus.doubts_prep_text()
    check("فيه النهارده", "حصتها النهارده" in t, t[:500])
    check("فيه بكرة", "حصتها بكرة" in t, t[:600])
    check("فيه تحذير القريبة", "حصته قريبة" in t, t[:700])
    check("فيه اسم المادة", "الجبر" in t, t[:500])

    # سؤال لمادة من غير جدول
    plus.doubt_add("eng", "إيه الفرق بين present perfect و past simple؟")
    rows = plus.doubts_prep_rows()
    check("تلاتة", len(rows) == 3, rows)
    check("من غير حصة آخر واحد", rows[-1]["in"] is None, rows[-1])

    # قفل سؤال
    plus.doubt_done(1)
    rows = plus.doubts_prep_rows()
    check("المقفول خرج", len(rows) == 2, rows)

    # مواد مهملة
    st = plus.load()
    st["items"]["alg::المعادلات"] = {"done": plus.today(), "reviews": 0, "next": "", "saved": False}
    plus.save(st)

    gaps = plus.class_gap_rows(7)
    check("مواد الجدول بس", len(gaps) == 2, gaps)
    by = {g["sid"]: g for g in gaps}
    check("الجبر اتحرك", by["alg"]["done"] == 1, by["alg"])
    check("الفقه لأ", by["fiqh"]["done"] == 0, by["fiqh"])
    check("الفقه فاضل ملفين", by["fiqh"]["left"] == 2, by["fiqh"])
    check("الفقه حصة واحدة", by["fiqh"]["lessons"] == 1, by["fiqh"])

    t = plus.class_gap_text()
    check("فيه المواد", "الفقه" in t and "الجبر" in t, t[:500])
    check("فيه التحذير", "ما خلّصتش فيهم" in t, t[:600])
    check("فيه اسم المهملة", "الفقه" in t.split("ما خلّصتش")[1], t[:600])

    # كل حاجة اتحركت
    st = plus.load()
    st["items"]["fiqh::الوضوء"] = {"done": plus.today(), "reviews": 0, "next": "", "saved": False}
    st["items"]["eng::الوحدة ١"] = {"done": plus.today(), "reviews": 0, "next": "", "saved": False}
    plus.save(st)
    t = plus.class_gap_text()
    check("كله اتحرك", "كل مواد جدولك اتحركت" in t, t[:600])

    # مفيش جدول
    for i in range(len(plus.class_rows()), 0, -1):
        plus.class_del(i)
    check("مفيش جدول", "مفيش حصص في جدولك" in plus.class_gap_text())

    # من الأوامر
    out = plus.handle_command("/doubtsprep")
    check("أمر doubtsprep", out and "مرتّبة بالحصص" in out[0], (out or [None])[0])
    out = plus.handle_command("/classgap")
    check("أمر classgap", out and "مواد في جدولك" in out[0], (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه doubtsprep", "/doubtsprep" in h)
    check("الدليل فيه classgap", "/classgap" in h)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات أسئلة-قبل-الحصة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
