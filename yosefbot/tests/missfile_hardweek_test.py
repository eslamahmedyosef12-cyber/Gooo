#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار أخطاء كل ملف /missfile و الملفات الصعبة أسبوعيًا /hardweek (البوت الخاص).

    python yosefbot/tests/missfile_hardweek_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-mh-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس %d" % i} for i in range(1, 4)]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس %d" % i} for i in range(1, 3)]},
    ])
    st = plus.load()
    st["misses"] = []
    st["items"] = {}
    plus.save(st)

    # ---------- فصل السبب عن الملف
    why, f = plus._split_miss_args("غفلة درس 3")
    check("السبب غفلة", why == "غفلة", why)
    check("الملف درس 3", f == "درس 3", f)
    why, f = plus._split_miss_args("مش فاهم درس 2")
    check("السبب مش فاهم", why == "مش فاهم", why)
    check("الملف درس 2", f == "درس 2", f)
    why, f = plus._split_miss_args("غفلة")
    check("من غير ملف", why == "غفلة" and f == "", (why, f))

    # ---------- أخطاء كل ملف
    check("مفيش ملفات", plus.miss_by_file() == [], plus.miss_by_file())
    text = plus.miss_by_file_text()
    check("النص بيشرح", "/miss fiqh" in text, text[:200])

    ok, msg = plus.add_miss("fiqh", "غفلة", "درس 3")
    check("اتسجلت بالملف", ok and "درس 3" in msg, msg)
    plus.add_miss("fiqh", "غفلة", "درس 3")
    plus.add_miss("fiqh", "مش فاهم", "درس 2")
    plus.add_miss("alg", "نسيان")   # من غير ملف

    rows = plus.miss_by_file()
    check("ملفين", len(rows) == 2, rows)
    check("درس 3 الأول", rows[0]["file"] == "درس 3" and rows[0]["n"] == 2, rows[0])
    check("السبب الغالب", rows[0]["top_why"] == "غفلة", rows[0])
    check("اسم المادة", rows[0]["name"] == "الفقه", rows[0])

    text = plus.miss_by_file_text()
    check("النص فيه الملف", "درس 3" in text, text)
    check("النص فيه العدد", "2 غلطة" in text, text)
    check("النص فيه نصيحة", "💡" in text, text)

    # فلترة بمادة
    alg_rows = plus.miss_by_file("alg")
    check("الجبر مفيش ملفات", alg_rows == [], alg_rows)

    # ---------- الملفات الصعبة أسبوعيًا
    d = plus.dt.date.fromisoformat(plus.today())
    st = plus.load()
    st["items"][plus.key("fiqh", "درس 1")] = {"hard": True, "done": plus.today()}
    st["items"][plus.key("fiqh", "درس 2")] = {"hard": True}
    st["items"][plus.key("alg", "درس 1")] = {"hard": True,
                                             "done": (d - dt.timedelta(days=20)).isoformat()}
    plus.save(st)

    hw = plus.hard_week(7)
    check("واحد خلص", len(hw["done"]) == 1 and hw["done"][0]["title"] == "درس 1", hw)
    check("واحد فاضل", len(hw["left"]) == 1 and hw["left"][0]["title"] == "درس 2", hw)

    text = plus.hard_week_text(7)
    check("النص فيه الخلاصة", "خلصت" in text, text[:300])
    check("النص فيه الفاضل", "لسه محتاج" in text, text)
    check("النص فيه focus", "/focus 25" in text, text)

    # مفيش صعب
    st = plus.load()
    st["items"] = {}
    plus.save(st)
    text = plus.hard_week_text(7)
    check("النص بيطلب تعليم", "/hard fiqh" in text, text[:200])

    # ---------- الأوامر
    res = plus.handle_command("/miss fiqh غفلة درس 2")
    check("الأمر /miss بيسجل الملف", res and res[0] and "درس 2" in res[0],
          (res or [None])[0])
    res = plus.handle_command("/missfile")
    check("الأمر /missfile شغال", res and res[0] and "أخطاء كل ملف" in res[0],
          (res or [None])[0])
    res = plus.handle_command("/hardweek")
    check("الأمر /hardweek شغال", res and res[0] and "الملفات الصعبة" in res[0],
          (res or [None])[0])

    hl = plus.help_text()
    for cmd in ("/missfile", "/hardweek"):
        check("الدليل فيه %s" % cmd, cmd in hl, hl[:200])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات أخطاء الملفات والملفات الصعبة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
