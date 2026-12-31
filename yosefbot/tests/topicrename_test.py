#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /topicrename (تغيير اسم موضوع) + /hardclear (شيل تعليم الصعب)."""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-tr-")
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

    # ---------- ١) مدخلات غلط
    bad, _ = plus.topic_rename("fiqh", "الوضوء", "الطهارة", plus.load())
    check("مفيش مواضيع", not bad)
    plus.topics_bulk_add("fiqh", "الوضوء 4, الصلاة 2", plus.load())
    bad2, _ = plus.topic_rename("xxx", "الوضوء", "الطهارة", plus.load())
    check("مادة غلط", not bad2)
    bad3, _ = plus.topic_rename("fiqh", "", "الطهارة", plus.load())
    check("من غير اسم قديم", not bad3)
    bad4, _ = plus.topic_rename("fiqh", "الوضوء", "", plus.load())
    check("من غير اسم جديد", not bad4)
    bad5, _ = plus.topic_rename("fiqh", "مش موجود", "الطهارة", plus.load())
    check("موضوع مش موجود", not bad5)
    bad6, _ = plus.topic_rename("fiqh", "الوضوء", "الصلاة", plus.load())
    check("اسم مكرر مرفوض", not bad6)
    bad7, _ = plus.topic_rename("fiqh", "الوضوء", "الوضوء", plus.load())
    check("نفس الاسم مرفوض", not bad7)

    # ---------- ٢) التغيير
    ok, msg = plus.topic_rename("fiqh", "الوضوء", "الطهارة", plus.load())
    check("اتغير", ok, msg)
    st = plus.load()
    check("الاسم القديم اتشال", "الوضوء" not in st["topics"]["fiqh"], st["topics"]["fiqh"])
    check("الاسم الجديد موجود", "الطهارة" in st["topics"]["fiqh"], st["topics"]["fiqh"])
    check("الثقة محفوظة", st["topics"]["fiqh"]["الطهارة"]["c"] == 4, st["topics"]["fiqh"])

    # ---------- ٣) مطابقة تقريبية
    ok2, _ = plus.topic_rename("fiqh", "الصل", "الصلاة كاملة", plus.load())
    check("المطابقة التقريبية", ok2)
    st = plus.load()
    check("اتسمت", "الصلاة كاملة" in st["topics"]["fiqh"], st["topics"]["fiqh"])

    # ---------- ٤) شيل تعليم الصعب
    bad8, _ = plus.hard_unmark("fiqh", "الوضوء", plus.load())
    check("مش متعلّم صعب", not bad8)
    plus.toggle_hard("fiqh", "الوضوء", plus.load())
    check("اتعلّم صعب", plus.is_hard("fiqh", "الوضوء", plus.load()))
    ok9, msg9 = plus.hard_unmark("fiqh", "الوضوء", plus.load())
    check("اتشال", ok9, msg9)
    check("مش صعب بعد كده", not plus.is_hard("fiqh", "الوضوء", plus.load()))
    bad10, _ = plus.hard_unmark("fiqh", "ملف_وهمي", plus.load())
    check("ملف مش موجود مرفوض", not bad10)

    # ---------- ٥) الأوامر شغالة
    res = plus.handle_command("/topicrename fiqh الطهارة طهارة")
    check("أمر التسمية شغال", bool(res and res[0]), res)
    plus.toggle_hard("alg", "المعادلات", plus.load())
    res2 = plus.handle_command("/hardclear alg المعادلات")
    check("أمر شيل الصعب شغال", bool(res2 and res2[0]), res2)
    check("اتشال فعلًا", not plus.is_hard("alg", "المعادلات", plus.load()))

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات تسمية المواضيع وشيل الصعب ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
