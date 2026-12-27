#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: ضيف على ملاحظة ملف /noteadd + ملاحظة على درجة /gradenote (البوت الخاص).

    python yosefbot/tests/noteadd_gradenote_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-ng-")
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
    ])

    # ---------- ملاحظة ملف
    ok, msg = plus.append_file_note("fiqh", 1, "راجع الخطوات")
    check("أول سطر", ok is True and "راجع الخطوات" in msg, msg)
    ok, msg = plus.append_file_note("fiqh", 1, "وكمان المثال")
    check("سطر تاني", ok is True, msg)
    note = plus.get_note("fiqh", "الوضوء")
    check("اتضاف مش اتمسح", "راجع الخطوات" in note and "وكمان المثال" in note, note)
    check("فيه التاريخ", "[" in note and "]" in note, note)

    view = plus.file_note_text("fiqh", 1)
    check("العرض فيه الملاحظة", "راجع الخطوات" in view, view[:300])
    check("العرض فيه الملف", "الوضوء" in view, view[:200])

    ok, msg = plus.append_file_note("fiqh", 99, "س")
    check("رقم غلط", ok is False and "مفيش ملف" in msg, msg)
    ok, msg = plus.append_file_note("fiqh", "x", "س")
    check("رقم مش رقم", ok is False and "رقم الملف" in msg, msg)
    ok, msg = plus.append_file_note("fiqh", 1, "   ")
    check("نص فاضي", ok is False and "اكتب الملاحظة" in msg, msg)
    ok, msg = plus.append_file_note("nope", 1, "س")
    check("مادة غلط", ok is False and "مش موجودة" in msg, msg)

    # ---------- ملاحظة على درجة
    st = plus.load()
    st["grades"] = {"fiqh": [
        {"s": 18, "m": 20, "w": 0, "t": "اختبار", "d": "2026-12-20"},
        {"s": 12, "m": 20, "w": 0, "t": "واجب", "d": "2026-12-21"},
    ]}
    plus.save(st)

    check("قبل أي ملاحظة", "مفيش ملاحظات على درجات" in plus.grade_notes_text(),
          plus.grade_notes_text()[:150])

    ok, msg = plus.set_grade_note("fiqh", 2, "نسيت سؤال ٣")
    check("ملاحظة اتسجلت", ok is True and "نسيت سؤال" in msg, msg)
    g = plus.load()["grades"]["fiqh"][1]
    check("متخزنة على الدرجة", g.get("note") == "نسيت سؤال ٣", g)

    view = plus.grade_note_text("fiqh", 2)
    check("عرض الدرجة", "نسيت سؤال ٣" in view, view[:300])
    check("عرض النسبة", "60%" in view, view[:300])

    listing = plus.grade_notes_text()
    check("القائمة فيها الملاحظة", "نسيت سؤال ٣" in listing and "الفقه" in listing, listing[:300])

    ok, msg = plus.set_grade_note("fiqh", 99, "س")
    check("درجة مش موجودة", ok is False and "مفيش درجة" in msg, msg)
    ok, msg = plus.set_grade_note("fiqh", 1, "  ")
    check("سبب فاضي", ok is False and "اكتب السبب" in msg, msg)

    # ---------- من الأوامر
    out = plus.handle_command("/noteadd fiqh 1")
    check("أمر عرض الملاحظة", out and "راجع الخطوات" in out[0], (out or [None])[0])
    out = plus.handle_command("/noteadd fiqh 2 سطر جديد")
    check("أمر الإضافة", out and "اتضافت" in out[0], (out or [None])[0])
    out = plus.handle_command("/أضف_ملاحظة fiqh 2 سطر تاني")
    check("العربي إضافة", out and "اتضافت" in out[0], (out or [None])[0])
    note2 = plus.get_note("fiqh", "الصلاة")
    check("اتضاف على التاني", "سطر جديد" in note2 and "سطر تاني" in note2, note2)

    out = plus.handle_command("/gradenote")
    check("أمر القائمة", out and "ملاحظاتك على درجاتك" in out[0], (out or [None])[0])
    out = plus.handle_command("/gradenote fiqh 1 نسيت التنسيق")
    check("أمر الملاحظة", out and "نسيت التنسيق" in out[0], (out or [None])[0])
    out = plus.handle_command("/ملاحظة_على_درجة fiqh 1")
    check("العربي عرض الدرجة", out and "نسيت التنسيق" in out[0], (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه noteadd", "/noteadd" in h, "")
    check("الدليل فيه gradenote", "/gradenote" in h, "")
    check("مفيش تكرار", h.count("/noteadd") == 1 and h.count("/gradenote") == 1, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الملاحظات على الملفات والدرجات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
