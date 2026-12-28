#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: كتبك بصفحاتها /book و /books (البوت الخاص).

    python yosefbot/tests/books_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-bk-")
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

    # فاضي
    t = plus.books_text()
    check("مفيش كتب", "مفيش كتب مسجلة" in t, t[:120])

    # إضافة
    ok, msg = plus.book_add("fiqh", "الفقه الميسر", 120)
    check("اتضاف", ok, msg)
    ok, msg = plus.book_add("alg", "جبر الصف الأول", "80")
    check("اتضاف نص", ok, msg)
    check("مكرر مرفوض", plus.book_add("fiqh", "الفقه الميسر", 120)[0] is False)
    check("مادة غلط", plus.book_add("zzz", "كتاب", 10)[0] is False)
    check("صفحات صفر", plus.book_add("fiqh", "كتاب تاني", 0)[0] is False)
    check("اسم فاضي", plus.book_add("fiqh", "   ", 10)[0] is False)

    rows = plus.book_rows()
    check("كتابين", len(rows) == 2, rows)
    check("اسم صح", rows[0]["name"] == "الفقه الميسر", rows[0])
    check("صفحات صح", rows[1]["pages"] == 80, rows[1])

    # تحديث الصفحة
    ok, msg = plus.book_set_page(1, 45)
    check("صفحة اتحددت", ok, msg)
    check("فيه النسبة", "38%" in msg, msg)
    check("فيه الفاضل", "75" in msg, msg)

    ok, msg = plus.book_set_page(1, 500)
    check("صفحة أكبر من الكتاب مرفوضة", ok is False, msg)
    check("رقم كتاب غلط", plus.book_set_page(9, 5)[0] is False)
    check("صفحة حروف", plus.book_set_page(1, "س")[0] is False)

    t = plus.books_text()
    check("فيه الاسم", "الفقه الميسر" in t, t[:400])
    check("فيه التقدم", "45/120" in t, t[:500])
    check("فيه الفاضل الكلي", "إجمالي الفاضل" in t, t[:600])

    # خلص كتاب
    ok, msg = plus.book_set_page(2, 80)
    check("خلص", ok and "خلصت الكتاب" in msg, msg)

    # مسح
    ok, msg = plus.book_del(2)
    check("اتمسح", ok, msg)
    check("فاضل واحد", len(plus.book_rows()) == 1, plus.book_rows())
    check("مسح رقم غلط", plus.book_del(7)[0] is False)

    # من الأوامر
    out = plus.handle_command("/book add fiqh كتاب جديد 30")
    check("أمر add", out and "اتسجل" in out[0], (out or [None])[0])
    out = plus.handle_command("/books")
    check("أمر books", out and "كتبك" in out[0], (out or [None])[0])
    out = plus.handle_command("/book 2 10")
    check("أمر تحديث", out and "10" in out[0], (out or [None])[0])
    out = plus.handle_command("/bookdel 2")
    check("أمر مسح", out and "اتشال" in out[0], (out or [None])[0])
    out = plus.handle_command("/book")
    check("book لوحده", out and "كتبك" in out[0], (out or [None])[0])

    # الحالة محفوظة بعد إعادة التحميل
    st = plus.load()
    check("محفوظ", len(st.get("books") or []) == 1, st.get("books"))

    h = plus.help_text()
    check("الدليل فيه book", "/book" in h)
    check("الدليل فيه books", "/books" in h)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات كتبي ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
