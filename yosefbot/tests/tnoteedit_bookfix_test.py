#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /tnoteedit (تعديل ملاحظة مدرس) + /bookfix (تصحيح صفحة كتاب) — يوسف بوت."""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-tnb-")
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

    # ---------- ١) تعديل ملاحظة مدرس
    ok, msg = plus.tnote_edit("1", "نص", plus.load())
    check("مفيش ملاحظات مرفوض", ok is False, msg)
    plus.tnote_add("fiqh", "ركز على أحكام السهو", plus.load())
    plus.tnote_add("alg", "حل مسائل أكتر", plus.load())

    ok, msg = plus.tnote_edit("1", "ركز على أحكام السهو والجماعة", plus.load())
    check("التعديل نجح", ok is True, msg)
    check("الرسالة فيها من/لـ", "من:" in msg and "لـ:" in msg, msg)
    st = plus.load()
    notes = [r["t"] for r in st["teacher_notes"]]
    check("الملاحظة الأولى اتعدّلت", "ركز على أحكام السهو والجماعة" in notes, notes)
    check("التانية ما اتلمستش", "حل مسائل أكتر" in notes, notes)

    ok, msg = plus.tnote_edit("5", "نص جديد", plus.load())
    check("رقم كبير مرفوض", ok is False, msg)
    ok, msg = plus.tnote_edit("1", "", plus.load())
    check("نص فاضي مرفوض", ok is False, msg)
    ok, msg = plus.tnote_edit("x", "نص جديد", plus.load())
    check("رقم مش رقم مرفوض", ok is False, msg)

    # ---------- ٢) تصحيح صفحة كتاب
    plus.book_add("fiqh", "الفقه الميسر", 120, plus.load())
    ok, msg = plus.book_fix("1", "45", plus.load())
    check("مفيش صفحة مسجلة: بيصلّح", ok is True, msg)
    st = plus.load()
    check("الصفحة بقت ٤٥", int(st["books"][0]["page"]) == 45, st["books"][0])

    # صفحة غلط اتسجلت → تصلّح ويظبط السجل
    plus.book_set_page(1, 60, plus.load())
    st = plus.load()
    log_before = len(st["book_log"])
    ok, msg = plus.book_fix("1", "45", plus.load())
    check("التصحيح نجح", ok is True, msg)
    check("الرسالة فيها ٦٠ و٤٥", "60" in msg and "45" in msg, msg)
    st = plus.load()
    check("الصفحة رجعت ٤٥", int(st["books"][0]["page"]) == 45, st["books"][0])
    check("السجل ما اتضاعفش", len(st["book_log"]) == log_before, st["book_log"])
    check("آخر سطر في السجل اتصلح", int(st["book_log"][-1]["page"]) == 45, st["book_log"][-1])

    ok, msg = plus.book_fix("1", "45", plus.load())
    check("نفس الصفحة مرفوض", ok is False, msg)
    ok, msg = plus.book_fix("1", "500", plus.load())
    check("صفحة أكبر من الكتاب مرفوضة", ok is False, msg)
    ok, msg = plus.book_fix("7", "10", plus.load())
    check("كتاب مش موجود مرفوض", ok is False, msg)
    ok, msg = plus.book_fix("1", "abc", plus.load())
    check("صفحة مش رقم مرفوضة", ok is False, msg)

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
