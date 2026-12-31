#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /topicbulk (مواضيع بالجملة) + /gradebulk (درجات بالجملة)."""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-tb-")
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

    # ---------- ١) مدخلات غلط
    ok, msg, n = plus.topics_bulk_add("xxx", "الوضوء 3", plus.load())
    check("مادة غلط", not ok and n == 0, msg)
    ok2, msg2, n2 = plus.topics_bulk_add("fiqh", "", plus.load())
    check("نص فاضي", not ok2, msg2)

    # ---------- ٢) إضافة مواضيع
    ok3, msg3, n3 = plus.topics_bulk_add("fiqh", "الوضوء 3, الصلاة 2, الزكاة 5", plus.load())
    check("٣ مواضيع", ok3 and n3 == 3, msg3)
    st = plus.load()
    t = st["topics"]["fiqh"]
    check("الوضوء ٣", t["الوضوء"]["c"] == 3, t)
    check("الصلاة ٢", t["الصلاة"]["c"] == 2, t)
    check("الزكاة ٥", t["الزكاة"]["c"] == 5, t)
    check("فيها تاريخ", bool(t["الوضوء"].get("d")), t["الوضوء"])

    # ---------- ٣) عناصر غلط وسط الصح
    ok4, msg4, n4 = plus.topics_bulk_add("fiqh", "الطهارة 9, النية 4", plus.load())
    check("واحد بس صح", ok4 and n4 == 1, (msg4, n4))
    check("الرسالة فيها تحذير", "مش فاهم" in msg4, msg4)
    st = plus.load()
    check("النية اتسجلت", st["topics"]["fiqh"]["النية"]["c"] == 4, st["topics"]["fiqh"])
    check("الطهارة مرفوضة", "الطهارة" not in st["topics"]["fiqh"], st["topics"]["fiqh"])

    # ---------- ٤) كلهم غلط
    ok5, _m5, n5 = plus.topics_bulk_add("fiqh", "بدون رقم", plus.load())
    check("مفيش تسجيل", not ok5 and n5 == 0)

    # ---------- ٥) درجات بالجملة
    ok6, msg6, added = plus.grades_bulk_add("fiqh", "18/20, 15/20", plus.load())
    check("درجتين", ok6 and len(added) == 2, msg6)
    st = plus.load()
    check("٢ درجات محفوظة", len(st["grades"]["fiqh"]) == 2, st["grades"]["fiqh"])
    check("الدرجة الأولى ١٨", st["grades"]["fiqh"][0]["s"] == 18.0, st["grades"]["fiqh"][0])

    ok7, msg7, added7 = plus.grades_bulk_add("fiqh", "20/20, كلام", plus.load())
    check("واحدة صح", ok7 and len(added7) == 1, (msg7, added7))
    check("الرسالة فيها تحذير", "مش فاهم" in msg7, msg7)

    bad, _m, bad_a = plus.grades_bulk_add("alg", "كلام", plus.load())
    check("مفيش درجات", not bad and bad_a == [])
    bad2, _m2, _a2 = plus.grades_bulk_add("xxx", "18/20", plus.load())
    check("مادة غلط للدرجات", not bad2)

    # ---------- ٦) الأوامر شغالة
    res = plus.handle_command("/topicbulk alg المعادلات 4, الدوال 2")
    check("أمر المواضيع شغال", bool(res and res[0]), res)
    st = plus.load()
    check("مواضيع الجبر اتحفظت", len(st["topics"].get("alg") or {}) == 2, st["topics"].get("alg"))
    res2 = plus.handle_command("/gradebulk alg 12/20")
    check("أمر الدرجات شغال", bool(res2 and res2[0]), res2)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات المواضيع والدرجات بالجملة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
