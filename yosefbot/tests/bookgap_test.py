#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: كتب وقفت فيها /bookgap + ورقة بنك الغلطات /mbsheet (البوت الخاص).

    python yosefbot/tests/bookgap_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-bg-")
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

    # مفيش كتب
    t = plus.book_gap_text()
    check("مفيش كتب واقفة", "مفيش كتب واقفة" in t, t[:200])
    check("مفيش صفوف", plus.book_gap_rows() == [], plus.book_gap_rows())

    # كتاب جديد = مش واقف
    plus.book_add("fiqh", "الفقه الميسر", 100)
    check("الجديد مش واقف", plus.book_gap_rows() == [], plus.book_gap_rows())

    # كتاب آخر تحديث من ١٠ أيام
    st = plus.load()
    old_day = (plus.now_local().date() - dt.timedelta(days=10)).isoformat()
    st["books"][0]["upd"] = old_day
    st["books"][0]["page"] = 30
    plus.save(st)

    rows = plus.book_gap_rows(7)
    check("واحد واقف", len(rows) == 1, rows)
    check("الفاضل ٧٠", rows[0]["left"] == 70, rows[0])
    check("الجاب ١٠", rows[0]["gap"] == 10, rows[0])

    t = plus.book_gap_text()
    check("فيه العنوان", "كتب وقفت فيها" in t, t[:200])
    check("فيه الاسم", "الفقه الميسر" in t, t[:400])
    check("فيه الأيام", "10" in t, t[:500])
    check("فيه الاقتراح", "/book 1 5" in t, t[:600])

    # عتبة أعلى = مش واقف
    check("١٥ يوم مفيش", plus.book_gap_rows(15) == [], plus.book_gap_rows(15))

    # كتاب خلص
    st = plus.load()
    st["books"][0]["page"] = 100
    plus.save(st)
    check("خلص مش واقف", plus.book_gap_rows(7) == [], plus.book_gap_rows(7))

    # ورقة الغلطات
    raw = plus.mb_sheet_txt()
    check("بايتس", isinstance(raw, bytes), type(raw))
    check("فاضية", "مفيش غلطات مفتوحة" in raw.decode("utf-8"), raw.decode("utf-8")[:150])

    st = plus.load()
    st["mistake_bank"] = [
        {"d": "2026-12-01", "sid": "fiqh", "what": "نسيت ترتيب الأركان", "why": "تسرعت", "fixed": ""},
        {"d": "2026-12-02", "sid": "alg", "what": "غلطت في الإشارة", "why": "", "fixed": ""},
        {"d": "2026-12-03", "sid": "fiqh", "what": "نسيت غسل اليدين", "why": "", "fixed": "2026-12-05"},
    ]
    plus.save(st)

    body = plus.mb_sheet_txt().decode("utf-8")
    check("عدد ٢", "عدد الغلطات: 2" in body, body[:300])
    check("فيه الفقه", "الفقه" in body, body[:500])
    check("فيه الجبر", "الجبر" in body, body[:600])
    check("فيه السبب", "تسرعت" in body, body[:600])
    check("المقفول مش موجود", "غسل اليدين" not in body, body[:800])
    check("فيه التشيك", "[ ]" in body, body[:600])

    # من الأوامر
    out = plus.handle_command("/bookgap")
    check("أمر bookgap", out and "كتب وقفت فيها" in out[0], (out or [None])[0])
    out = plus.handle_command("/mbsheet")
    check("أمر mbsheet", out and out[2] == "mbsheet", (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه bookgap", "/bookgap" in h)
    check("الدليل فيه mbsheet", "/mbsheet" in h)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات كتب-واقفة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
