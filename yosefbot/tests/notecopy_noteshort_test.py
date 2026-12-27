#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: انسخ ملاحظة /notecopy + ملاحظات قصيرة /noteshort (البوت الخاص).

    python yosefbot/tests/notecopy_noteshort_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-nc-")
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

    # ---------- انسخ ملاحظة
    ok, msg = plus.copy_note("fiqh", 1, 2)
    check("مفيش ملاحظة", ok is False and "مفيش ملاحظة" in msg, msg)
    ok, msg = plus.copy_note("nope", 1, 2)
    check("مادة غلط", ok is False and "مش موجودة" in msg, msg)
    ok, msg = plus.copy_note("fiqh", "x", 2)
    check("رقم غلط", ok is False and "رقمي الملفين" in msg, msg)
    ok, msg = plus.copy_note("fiqh", 1, 99)
    check("ملف مش موجود", ok is False and "مفيش ملف" in msg, msg)
    ok, msg = plus.copy_note("fiqh", 1, 1)
    check("نفس الملف", ok is False and "نفس الحاجة" in msg, msg)

    plus.add_note("fiqh", "الوضوء", "راجع الخطوات بالترتيب")
    ok, msg = plus.copy_note("fiqh", 1, 2)
    check("اتنقلت", ok is True and "اتنقلت" in msg, msg)
    dst = plus.get_note("fiqh", "الصلاة")
    check("الملاحظة في التاني", "راجع الخطوات بالترتيب" in dst, dst)
    check("فيه المصدر", "الوضوء" in dst, dst)
    src = plus.get_note("fiqh", "الوضوء")
    check("المصدر لسه", "راجع الخطوات بالترتيب" in src, src)

    # ---------- ملاحظات قصيرة
    check("مفيش قصيرة", "مفيش ملاحظات قصيرة" in plus.short_notes_text(),
          plus.short_notes_text()[:150])

    plus.add_note("fiqh", "الصلاة", "ص")
    rows = plus.short_notes_rows()
    check("لقى القصيرة", len(rows) == 1 and rows[0]["title"] == "الصلاة", rows)
    check("الطول", rows[0]["n"] == 1, rows[0])

    txt = plus.short_notes_text()
    check("عنوان القصيرة", "ملاحظات قصيرة" in txt, txt[:200])
    check("فيه العدد", "1</b> ملاحظة" in txt, txt[:300])
    check("فيه الملف", "الصلاة" in txt, txt[:400])
    check("فيه التلميح", "/noteadd" in txt, txt[:600])

    # ملاحظة موضوع عام مش بتتحسب
    st = plus.load()
    st["notes"]["fiqh::*"] = "قص"
    plus.save(st)
    rows = plus.short_notes_rows()
    check("الموضوع العام مستبعد", all(r["title"] != "*" for r in rows), rows)

    # ---------- من الأوامر
    out = plus.handle_command("/notecopy fiqh 1 2")
    check("أمر notecopy", out and ("اتنقلت" in out[0] or "نفس الحاجة" in out[0]),
          (out or [None])[0])
    out = plus.handle_command("/انسخ_ملاحظة fiqh 1 2")
    check("العربي نسخ", out and "اتنقلت" in out[0], (out or [None])[0])
    out = plus.handle_command("/noteshort")
    check("أمر noteshort", out and "ملاحظات قصيرة" in out[0], (out or [None])[0])
    out = plus.handle_command("/ملاحظات_قصيرة")
    check("العربي قصيرة", out and "ملاحظات قصيرة" in out[0], (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه notecopy", "/notecopy" in h, "")
    check("الدليل فيه noteshort", "/noteshort" in h, "")
    check("مفيش تكرار", h.count("/notecopy") == 1 and h.count("/noteshort") == 1, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات نسخ الملاحظات والملاحظات القصيرة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
