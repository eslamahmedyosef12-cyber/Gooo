#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار توقع النتيجة وأفضل يوم (البوت الخاص).

    python yosefbot/tests/projection_bestday_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-pb-")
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


def reset():
    st = plus.load()
    st["items"] = {}
    st["grades"] = {}
    plus.save(st)
    return plus.load()


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس %d" % i} for i in range(1, 4)]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس %d" % i} for i in range(1, 3)]},
    ])

    # ---------- مفيش درجات
    reset()
    text = plus.projection_text()
    check("مفيش درجات بيشرح", "مفيش درجات" in text, text[:100])
    check("قائمة فاضية", plus.projected_grades() == [])

    # ---------- درجات بالوزن
    reset()
    plus.add_grade("fiqh", "18/20")   # 90%
    plus.add_grade("alg", "10/20")    # 50%
    rows = plus.projected_grades()
    check("مادتين", len(rows) == 2, rows)
    fiqh = next(r for r in rows if r["sid"] == "fiqh")
    check("متوسط الفقه ٩٠", int(round(fiqh["avg"])) == 90, fiqh)
    check("المتوقع = المتوسط من غير وزن", int(round(fiqh["projected"])) == 90, fiqh)

    text = plus.projection_text()
    check("النص فيه التوقع", "متوقع" in text, text[:300])
    check("النص فيه الإجمالي", "الإجمالي المتوقع" in text, text[-300:])
    check("النص فيه أضعف مادة", "أضعف مادة" in text, text[-300:])

    # ---------- بوزن: اتقفل جزء
    reset()
    st = plus.load()
    st["grades"]["fiqh"] = [
        {"s": 18, "m": 20, "w": 40, "t": "نص الترم", "d": "2026-12-01"},
    ]
    plus.save(st)
    rows = plus.projected_grades(plus.load())
    fiqh = next(r for r in rows if r["sid"] == "fiqh")
    check("الوزن اتقفل ٤٠", int(round(fiqh["used"])) == 40, fiqh)
    check("المتوقع ٩٠ برضه", int(round(fiqh["projected"])) == 90, fiqh)

    # ---------- أفضل يوم
    reset()
    counts, best, total = plus.best_weekday()
    check("مفيش أيام من غير إنجاز", total == 0 and best is None, (counts, best))
    text = plus.bestday_text()
    check("النص بيشرح", "مفيش إنجاز" in text, text[:100])

    st = plus.load()
    monday = dt.date(2026, 12, 21)  # الاتنين
    for i in (1, 2, 3):
        st["items"][plus.key("fiqh", "درس %d" % i)] = {
            "done": monday.isoformat(), "reviews": 0, "next": "", "saved": False}
    st["items"][plus.key("alg", "درس 1")] = {
        "done": (monday + dt.timedelta(days=2)).isoformat(), "reviews": 0, "next": "", "saved": False}
    plus.save(st)

    counts, best, total = plus.best_weekday()
    check("٤ ملفات", total == 4, total)
    check("أفضل يوم الاتنين", best == 0, (counts, best))
    check("الاتنين فيه ٣", counts[0] == 3, counts)
    text = plus.bestday_text()
    check("النص فيه الاتنين", "الاتنين" in text, text[:300])
    check("النص فيه أكتر يوم", "أكتر يوم" in text, text[-300:])

    # ---------- الأوامر
    out = plus.handle_command("/projection", sections=plus.SECTIONS)
    check("أمر /projection شغال", out and "متوقع مجموعك" in out[0], out and out[0][:80])
    out = plus.handle_command("/bestday", sections=plus.SECTIONS)
    check("أمر /bestday شغال", out and "أفضل أيام" in out[0], out and out[0][:80])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        for f in FAILS:
            print(" -", f)
        return 1
    print("كل اختبارات التوقع وأفضل يوم ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
