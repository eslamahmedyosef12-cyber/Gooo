#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار المواد المهملة وجدول الدرجات والهدف (البوت الخاص).

    python yosefbot/tests/neglected_gradeboard_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-neg-")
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
    plus.save(st)
    return plus.load()


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس %d" % i} for i in range(1, 6)]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس %d" % i} for i in range(1, 4)]},
        {"k": "nahw", "n": "النحو", "items": [{"t": "درس 1"}]},
    ])
    today = dt.date.today()

    # ---------- مفيش بيانات: كل المواد مهملة (مابدأتش)
    reset()
    rows = plus.neglected_subjects()
    keys = [r["k"] for r in rows]
    check("كل المواد ظاهرة في الأول", set(keys) == {"fiqh", "alg", "nahw"}, keys)
    check("سبب المهملة مابدأتش", all(r["reason"] == "مابدأتش خالص" for r in rows), rows[0])
    text = plus.neglected_text()
    check("النص فيه العنوان", "مواد مهملة" in text, text[:80])
    check("النص فيه اقتراح ملف", "ابدأ بـ" in text, text[:300])

    # ---------- مادة اشتغلت النهارده مش مهملة
    reset()
    plus.mark("fiqh", "درس 1")
    rows = plus.neglected_subjects()
    keys = [r["k"] for r in rows]
    check("المادة اللي اشتغلت النهارده مش مهملة", "fiqh" not in keys, keys)
    check("الباقي مهمل", "alg" in keys and "nahw" in keys, keys)

    # ---------- مادة بقالها ١٠ أيام
    reset()
    st = plus.load()
    old = (today - dt.timedelta(days=10)).isoformat()
    st["items"][plus.key("alg", "درس 1")] = {"done": old, "reviews": 0, "next": "", "saved": False}
    plus.save(st)
    rows = plus.neglected_subjects()
    alg = next(r for r in rows if r["k"] == "alg")
    check("عدد الأيام اتحدد", alg["gap"] == 10, alg["gap"])
    check("السبب فيه عدد الأيام", "10 يوم" in alg["reason"], alg["reason"])
    check("اللي مابدأش بيجي قبل المهملة", rows[0]["gap"] is None and rows[0]["k"] != "alg",
          [(r["k"], r["gap"]) for r in rows])
    check("المهملة بعدهم بالترتيب", next(i for i, r in enumerate(rows) if r["k"] == "alg") ==
          len([r for r in rows if r["gap"] is None]), [(r["k"], r["gap"]) for r in rows])

    # ---------- مادة خلصت مش مهملة
    reset()
    st = plus.load()
    for i in range(1, 4):
        st["items"][plus.key("alg", "درس %d" % i)] = {
            "done": (today - dt.timedelta(days=20)).isoformat(), "reviews": 0, "next": "", "saved": False}
    plus.save(st)
    rows = plus.neglected_subjects()
    check("المادة المخلصة مش مهملة", "alg" not in [r["k"] for r in rows], [r["k"] for r in rows])

    # ---------- جدول الدرجات
    reset()
    plus.add_grade("fiqh", "18/20")
    plus.add_grade("alg", "10/20")
    plus.set_target("fiqh", 90)
    text = plus.gradeboard_text()
    check("الجدول فيه العنوان", "درجاتك وهدفك" in text, text[:80])
    check("الجدول فيه الفقه", "الفقه" in text, text[:400])
    check("الجدول فيه الهدف", "هدفك 90%" in text, text[:400])
    check("الجدول بيقول محتاج كام", "محتاج" in text or "عدّيت الهدف" in text, text[:400])
    check("الجدول بيوضح مواد من غير هدف", "من غير هدف" in text, text[-300:])

    # من غير درجات
    reset()
    text = plus.gradeboard_text()
    check("من غير درجات بيشرح", "مفيش درجات" in text, text[:80])

    # ---------- الأوامر
    out = plus.handle_command("/neglected", sections=plus.SECTIONS)
    check("أمر /neglected شغال", out and "مواد مهملة" in out[0], out and out[0][:80])
    out = plus.handle_command("/gradeboard", sections=plus.SECTIONS)
    check("أمر /gradeboard شغال", out and ("درجاتك وهدفك" in out[0]), out and out[0][:80])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        for f in FAILS:
            print(" -", f)
        return 1
    print("كل اختبارات المواد المهملة وجدول الدرجات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
