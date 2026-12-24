#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار ملفات من غير ملاحظات /missingnotes وتنفيذ هدف اليوم /planhit (البوت الخاص).

    python yosefbot/tests/missingnotes_planhit_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-mn-")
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
    st["notes"] = {}
    st["daily_goal"] = {"files": 1}
    plus.save(st)
    return plus.load()


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس %d" % i} for i in range(1, 4)]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس %d" % i} for i in range(1, 3)]},
    ])
    reset()
    today = plus.now_local().date()

    # ---------- مفيش ملفات خلصت
    check("مفيش ملفات", plus.missing_notes() == [], plus.missing_notes())
    text = plus.missing_notes_text()
    check("النص بيشرح", "لسه ما خلصتش" in text, text[:150])

    # ---------- ملفين خلصوا من غير ملاحظات + واحد بملاحظة
    st = plus.load()
    st["items"] = {
        plus.key("fiqh", "درس 1"): {"done": (today - dt.timedelta(days=2)).isoformat()},
        plus.key("fiqh", "درس 2"): {"done": today.isoformat()},
        plus.key("alg", "درس 1"): {"done": today.isoformat()},
    }
    st["notes"] = {plus.key("alg", "درس 1"): "قانون الجمع"}
    plus.save(st)

    rows = plus.missing_notes()
    check("اتنين ناقصين", len(rows) == 2, rows)
    check("الأقدم الأول", rows[0]["title"] == "درس 1", rows[0])
    check("اللي عليه ملاحظة مش موجود", all(r["title"] != "درس 1" or r["sid"] != "alg"
                                          for r in rows), rows)

    text = plus.missing_notes_text()
    check("النص فيه الفقه", "الفقه" in text, text[:300])
    check("النص فيه العدد", "2" in text, text)
    check("النص فيه النسبة", "33%" in text, text)
    check("النص فيه النصيحة", "ملاحظة" in text, text)

    # ---------- كلهم عليهم ملاحظات
    st = plus.load()
    st["notes"] = {plus.key("fiqh", "درس 1"): "أ", plus.key("fiqh", "درس 2"): "ب",
                   plus.key("alg", "درس 1"): "ج"}
    plus.save(st)
    check("مفيش ناقص", plus.missing_notes() == [], plus.missing_notes())
    text = plus.missing_notes_text()
    check("النص بيقول تمام", "عليه ملاحظة" in text, text)

    # ---------- تنفيذ هدف اليوم
    reset()
    st0 = plus.load()
    st0["daily_goal"] = {"files": 0}
    plus.save(st0)
    d = plus.daily_goal_hits()
    check("مفيش هدف", d["goal"] == 0 and d["rows"] == [], d)
    text = plus.planhit_text()
    check("النص بيشرح", "/dgoal" in text, text[:150])

    st = plus.load()
    st["daily_goal"] = {"files": 1}
    st["items"] = {
        plus.key("fiqh", "درس 1"): {"done": today.isoformat()},
        plus.key("fiqh", "درس 2"): {"done": (today - dt.timedelta(days=1)).isoformat()},
        plus.key("alg", "درس 1"): {"done": (today - dt.timedelta(days=3)).isoformat()},
    }
    plus.save(st)

    d = plus.daily_goal_hits()
    check("الهدف ١", d["goal"] == 1, d)
    check("١٤ يوم", d["total"] == 14, d["total"])
    check("٣ أيام وصل", d["hits"] == 3, d["hits"])
    check("النهارده وصل", d["rows"][0]["hit"] is True, d["rows"][0])
    check("قبل يومين لأ", d["rows"][2]["hit"] is False, d["rows"][2])
    check("أطول سلسلة ٢", d["streak"] == 2, d["streak"])

    text = plus.planhit_text()
    check("النص فيه الهدف", "هدفك" in text, text[:300])
    check("النص فيه النسبة", "%" in text, text)
    check("النص فيه وصلت", "وصلت هدفك" in text, text)
    check("النص فيه آخر ٧", "آخر ٧ أيام" in text, text)
    check("النص فيه ✅", "✅" in text, text)
    check("النص فيه ⚪", "⚪" in text, text)

    # ---------- هدف أكبر
    st = plus.load()
    st["daily_goal"] = {"files": 3}
    plus.save(st)
    d = plus.daily_goal_hits()
    check("بهدف ٣ مفيش يوم وصل", d["hits"] == 0, d["hits"])
    text = plus.planhit_text()
    check("النص بيشجع", "ملف واحد" in text or "يفرق" in text, text)

    # ---------- الأوامر
    res = plus.handle_command("/missingnotes")
    check("الأمر /missingnotes شغال", res is not None and res[0] and "من غير ملاحظات" in res[0],
          (res or [None])[0])
    res = plus.handle_command("/planhit")
    check("الأمر /planhit شغال", res is not None and res[0] and "هدف اليوم" in res[0],
          (res or [None])[0])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الملاحظات الناقصة وتنفيذ الهدف ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
