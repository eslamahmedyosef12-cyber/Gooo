#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: تصحيح الإدخال الغلط — /delgrade و /mbdel (البوت الخاص).

    python yosefbot/tests/delgrade_mbdel_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-del-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس ١"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس ١"}]},
    ])
    st = plus.load()

    # ---------- حذف درجة
    ok, msg = plus.del_grade("fiqh", "1", st=plus.load())
    check("مفيش درجات", ok is False and "مفيش درجة" in msg, msg)
    ok, msg = plus.del_grade("xyz", "1", st=plus.load())
    check("مادة مش موجودة", ok is False and "مش موجودة" in msg, msg)

    for spec in ("18/20", "15/20", "12/20"):
        plus.add_grade("fiqh", spec, name="اختبار", st=plus.load())
    plus.add_grade("alg", "9/10", st=plus.load())
    st = plus.load()
    check("٣ درجات فقه", len(st["grades"]["fiqh"]) == 3, st["grades"]["fiqh"])
    check("درجة جبر واحدة", len(st["grades"]["alg"]) == 1, st["grades"]["alg"])

    ok, msg = plus.del_grade("fiqh", "9", st=plus.load())
    check("رقم غلط مرفوض", ok is False and "مفيش درجة رقم 9" in msg, msg)
    ok, msg = plus.del_grade("fiqh", "abc", st=plus.load())
    check("رقم مش رقم", ok is False, msg)

    ok, msg = plus.del_grade("fiqh", "2", st=plus.load())
    st = plus.load()
    check("اتشالت الدرجة التانية", ok is True and len(st["grades"]["fiqh"]) == 2, msg)
    left = [float(r["s"]) for r in st["grades"]["fiqh"]]
    check("الـ15 هي اللي اتشالت", left == [18.0, 12.0], left)
    check("الرسالة فيها الدرجة", "15" in msg, msg)
    check("الجبر متأثرش", len(st["grades"]["alg"]) == 1, st["grades"]["alg"])

    rows = plus.grade_rows_numbered("fiqh", st=st)
    check("الترقيم ١،٢", [r["n"] for r in rows] == [1, 2], rows)
    check("الترقيم بيوصل للدرجة الصح", rows[1]["s"] == 12.0, rows)

    # ---------- حذف غلطة
    ok, msg = plus.del_mistake_item("1", st=plus.load())
    check("بنك فاضي", ok is False and "مفيش غلطة" in msg, msg)

    plus.add_mistake_item("fiqh", "نسيت الترتيب", "نسيان", st=plus.load())
    plus.add_mistake_item("alg", "غلطت في الإشارة", "غفلة", st=plus.load())
    plus.add_mistake_item("fiqh", "مقريتش السؤال", "قراءة السؤال", st=plus.load())
    st = plus.load()
    check("٣ غلطات", len(st["mistake_bank"]) == 3, st["mistake_bank"])

    plus.fix_mistake_item("1", st=plus.load())  # نقفل الأولى
    st = plus.load()
    open_rows = plus.mistake_bank_rows(st)
    check("المفتوح ٢", len(open_rows) == 2, open_rows)

    ok, msg = plus.del_mistake_item("2", st=plus.load())
    st = plus.load()
    check("اتشالت الغلطة المفتوحة التانية", ok is True and len(st["mistake_bank"]) == 2, msg)
    whats = [str(r.get("what")) for r in st["mistake_bank"]]
    check("اللي اتشالت هي «مقريتش السؤال»", "مقريتش السؤال" not in whats, whats)
    check("المقفولة لسه موجودة", any(r.get("fixed") for r in st["mistake_bank"]),
          st["mistake_bank"])
    check("الرسالة فيها نص الغلطة", "مقريتش" in msg, msg)

    ok, msg = plus.del_mistake_item("5", st=plus.load())
    check("رقم كبير مرفوض", ok is False and "مفيش غلطة مفتوحة رقم 5" in msg, msg)

    # ---------- الأوامر موصولة
    res = plus.handle_command("/delgrade fiqh 1")
    check("أمر /delgrade شغال", bool(res) and bool(res[0]), (res or [""])[0][:80])
    res = plus.handle_command("/delgrade")
    check("أمر /delgrade من غير وسائط", bool(res) and "/delgrade" in res[0],
          (res or [""])[0][:120])
    res = plus.handle_command("/mbdel 1")
    check("أمر /mbdel شغال", bool(res) and bool(res[0]), (res or [""])[0][:80])
    res = plus.handle_command("/mbdel")
    check("أمر /mbdel من غير وسائط", bool(res) and "/mbdel" in res[0],
          (res or [""])[0][:120])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات تصحيح الإدخال ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
