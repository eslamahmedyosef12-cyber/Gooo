#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /bookimport (كتب دفعة) + /missimport (أخطاء دفعة) — يوسف بوت."""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-bmi-")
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

    # ---------- ١) كتب دفعة واحدة
    ok, msg = plus.book_import("", "كتاب::100", plus.load())
    check("مادة فاضية مرفوضة", ok is False, msg)
    ok, msg = plus.book_import("fiqh", "", plus.load())
    check("نص فاضي مرفوض", ok is False, msg)
    ok, msg = plus.book_import("fiqh", "بدون صفحات", plus.load())
    check("سطر من غير :: مرفوض", ok is False, msg)
    check("الرسالة فيها الشكل", "الاسم::عدد الصفحات" in msg, msg)

    ok, msg = plus.book_import("fiqh", "الفقه الميسر::120 | الأربعين::80", plus.load())
    check("الكتب اتضافت", ok is True, msg)
    check("الرسالة فيها ٢", "<b>2</b>" in msg, msg)
    books = plus.book_rows(plus.load())
    check("كتابين", len(books) == 2, books)
    names = [b["name"] for b in books]
    check("الأسماء صح", "الفقه الميسر" in names and "الأربعين" in names, names)
    check("الصفحات صح", any(int(b["pages"]) == 120 for b in books), books)

    ok, msg = plus.book_import("fiqh", "الفقه الميسر::120 | جديد::50", plus.load())
    check("المكرر بيتخطى", ok is True and "<b>1</b>" in msg, msg)
    check("بقى ٣ كتب", len(plus.book_rows(plus.load())) == 3, plus.book_rows(plus.load()))

    # ---------- ٢) أخطاء دفعة واحدة
    ok, msg = plus.miss_import("", "غفلة", plus.load())
    check("مادة فاضية مرفوضة", ok is False, msg)
    ok, msg = plus.miss_import("fiqh", "", plus.load())
    check("نص فاضي مرفوض", ok is False, msg)
    ok, msg = plus.miss_import("fiqh", "سبب غريب", plus.load())
    check("سبب حر بيتسجل زي ما هو", ok is True, msg)
    st0 = plus.load()
    check("السبب الحر محفوظ", any(r["why"] == "سبب غريب" for r in st0["misses"]),
          st0["misses"])
    plus.save({**st0, "misses": []})

    ok, msg = plus.miss_import("fiqh", "غفلة | نسيان | وقت", plus.load())
    check("الأخطاء اتسجلت", ok is True, msg)
    check("الرسالة فيها ٣", "<b>3</b>" in msg, msg)
    st = plus.load()
    check("٣ أخطاء في الحالة", len(st["misses"]) == 3, st["misses"])
    check("الأسباب صح", sorted(r["why"] for r in st["misses"]) == sorted(["غفلة", "نسيان", "وقت"]),
          st["misses"])

    ok, msg = plus.miss_import("fiqh", "غفلة | كلام غريب", plus.load())
    check("المختلط بيسجل الاتنين", ok is True and "<b>2</b>" in msg, msg)
    check("بقى ٥ أخطاء", len(plus.load()["misses"]) == 5, plus.load()["misses"])
    check("السبب المعروف اتحوّل لمفتاح",
          sum(1 for r in plus.load()["misses"] if r["why"] == "غفلة") == 2,
          plus.load()["misses"])

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
