#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: امسح ملف /delfile + نضّف مادة /subjectclean (البوت الخاص).

    python yosefbot/tests/delfile_subjectclean_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-df-")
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


def day(offset):
    return (dt.date.fromisoformat(plus.today()) - dt.timedelta(days=offset)).isoformat()


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}]},
    ])

    # ---------- مفيش ملفات مضافة
    ok, msg = plus.delete_file("alg", 1)
    check("مفيش ملفات مضافة", ok is False and "مفيش ملفات ضفتها" in msg, msg)
    ok, msg = plus.delete_file("nope", 1)
    check("مادة غلط", ok is False and "مش موجودة" in msg, msg)

    # ---------- نضيف ملفات
    st = plus.load()
    st["custom_items"] = {"fiqh": ["ملف أ", "ملف ب", "ملف ج"]}
    st["items"] = {"fiqh::ملف ب": {"done": day(2)}}
    plus.save(st)

    ok, msg = plus.delete_file("fiqh", 1)
    check("اتمسح الأول", ok is True and "ملف أ" in msg, msg)
    check("فضل ٢", len(plus.custom_items("fiqh")) == 2, plus.custom_items("fiqh"))
    ok, msg = plus.delete_file("fiqh", 99)
    check("رقم غلط", ok is False and "مفيش ملف" in msg, msg)
    ok, msg = plus.delete_file("fiqh", "x")
    check("رقم مش رقم", ok is False and "اكتب رقم الملف" in msg, msg)

    # ---------- نضّف المادة
    rows = plus.subject_clean_rows("fiqh")
    titles = [r["title"] for r in rows]
    check("الملف اللي عليه شغل مستبعد", "ملف ب" not in titles, titles)
    check("فيه ملف ج", "ملف ج" in titles, titles)

    text, kb = plus.subject_clean_text("fiqh", False)
    check("عنوان التنضيف", "ملفات ممكن تتشال" in text, text[:200])
    check("فيه الملف", "ملف ج" in text, text[:400])
    check("فيه التأكيد", "/subjectclean fiqh yes" in text, text[:500])
    check("فيه كيبورد", bool(kb), kb)

    text2, _kb = plus.subject_clean_text("fiqh", True)
    check("اتنضف", "اتمسح" in text2, text2[:200])
    check("مفيش ملفات فاضلة", plus.custom_items("fiqh") == ["ملف ب"], plus.custom_items("fiqh"))
    check("الملف المشغول لسه", "ملف ب" in plus.custom_items("fiqh"), plus.custom_items("fiqh"))

    text3, _kb = plus.subject_clean_text("fiqh", False)
    check("مفيش حاجة تتشال", "مارضيتش تلمسها" in text3, text3[:200])
    text4, _kb = plus.subject_clean_text("nope", False)
    check("مادة غلط", "مش موجودة" in text4, text4[:120])

    # ---------- من الأوامر
    out = plus.handle_command("/delfile fiqh 1")
    check("أمر delfile", out and "اتمسح" in out[0], (out or [None])[0])
    out = plus.handle_command("/امسح_ملف fiqh 1")
    check("العربي امسح ملف", out and ("اتمسح" in out[0] or "مفيش ملف" in out[0]),
          (out or [None])[0])
    out = plus.handle_command("/subjectclean")
    check("أمر من غير مادة", out and "subjectclean" in out[0], (out or [None])[0])
    out = plus.handle_command("/subjectclean fiqh")
    check("أمر التنضيف", out and ("ملفات ممكن تتشال" in out[0] or "مارضيتش تلمسها" in out[0]),
          (out or [None])[0])
    out = plus.handle_command("/نضّف_مادة fiqh yes")
    check("العربي تنضيف", out and ("اتمسح" in out[0] or "مارضيتش تلمسها" in out[0]),
          (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه delfile", "/delfile" in h, "")
    check("الدليل فيه subjectclean", "/subjectclean" in h, "")
    check("مفيش تكرار", h.count("/delfile") == 1 and h.count("/subjectclean") == 1, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات مسح الملفات وتنضيف المادة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
