#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: سلسلة القراءة /bookstreak + غلطات اتصلحت /mbfixed (البوت الخاص).

    python yosefbot/tests/bookstreak_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-bk2-")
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
    s = plus.book_streak()
    check("مفيش سلسلة", s["cur"] == 0 and s["best"] == 0, s)
    t = plus.book_streak_text()
    check("نص فاضي", "لسه ما حدّثتش" in t, t[:200])

    # سلسلة من ٣ أيام
    today_d = plus.now_local().date()
    st = plus.load()
    st["book_log"] = [
        {"d": (today_d - dt.timedelta(days=2)).isoformat(), "name": "الفقه الميسر", "page": 5},
        {"d": (today_d - dt.timedelta(days=1)).isoformat(), "name": "الفقه الميسر", "page": 12},
        {"d": today_d.isoformat(), "name": "الفقه الميسر", "page": 20},
    ]
    plus.save(st)

    s = plus.book_streak()
    check("سلسلة ٣", s["cur"] == 3, s)
    check("أطول ٣", s["best"] == 3, s)
    check("آخر يوم", s["last"] == today_d.isoformat(), s)

    t = plus.book_streak_text()
    check("فيه السلسلة", "3" in t, t[:300])
    check("فيه التشجيع", "كمّل النهارده" in t, t[:400])

    # من غير النهارده
    st = plus.load()
    st["book_log"] = [r for r in st["book_log"] if r["d"] != today_d.isoformat()]
    plus.save(st)
    s = plus.book_streak()
    check("من إمبارح ٢", s["cur"] == 2, s)

    # فجوة
    st = plus.load()
    st["book_log"] = [{"d": (today_d - dt.timedelta(days=10)).isoformat(),
                       "name": "الفقه الميسر", "page": 3}]
    plus.save(st)
    s = plus.book_streak()
    check("اتكسرت", s["cur"] == 0, s)
    check("أطول ١", s["best"] == 1, s)

    # غلطات اتصلحت
    t = plus.mb_fixed_text()
    check("مفيش", "مفيش غلطات اتقفلت" in t, t[:200])

    st = plus.load()
    st["mistake_bank"] = [
        {"d": "2026-12-01", "sid": "fiqh", "what": "نسيت الترتيب",
         "fixed": (today_d - dt.timedelta(days=2)).isoformat()},
        {"d": "2026-12-02", "sid": "alg", "what": "غلطت في الإشارة",
         "fixed": (today_d - dt.timedelta(days=20)).isoformat()},
        {"d": "2026-12-03", "sid": "fiqh", "what": "لسه مفتوحة", "fixed": ""},
    ]
    plus.save(st)

    rows = plus.mb_fixed_rows(7)
    check("واحدة في الأسبوع", len(rows) == 1, rows)
    check("النص صح", "الترتيب" in rows[0]["what"], rows[0])

    t = plus.mb_fixed_text()
    check("فيه العنوان", "غلطات صلحتها" in t, t[:200])
    check("فيه النص", "الترتيب" in t, t[:400])
    check("القديمة مش موجودة", "الإشارة" not in t, t[:500])
    check("فيه المفتوح", "فاضل مفتوح" in t, t[:600])

    # من الأوامر
    out = plus.handle_command("/bookstreak")
    check("أمر bookstreak", out and "سلسلة القراءة" in out[0], (out or [None])[0])
    out = plus.handle_command("/mbfixed")
    check("أمر mbfixed", out and "غلطات صلحتها" in out[0], (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه bookstreak", "/bookstreak" in h)
    check("الدليل فيه mbfixed", "/mbfixed" in h)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات سلسلة-القراءة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
