#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: تكلفة الملف /filecost + تفاوت الدرجات /gradespread (البوت الخاص).

    python yosefbot/tests/filecost_gradespread_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-fg-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}, {"t": "الصلاة"}, {"t": "الزكاة"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}]},
    ])

    # ---------- فاضي
    st = plus.load()
    check("تكلفة فاضية", "مفيش جلسات" in plus.file_cost_text(st), plus.file_cost_text(st)[:150])
    check("تفاوت فاضي", "درجتين على الأقل" in plus.grade_spread_text(st),
          plus.grade_spread_text(st)[:150])

    # ---------- نزرع
    st = plus.load()
    st["sessions_log"] = [
        {"ts": day(0) + "T09:00:00", "min": 40, "item": "الوضوء"},
        {"ts": day(1) + "T09:00:00", "min": 40, "item": "الصلاة"},
        {"ts": day(2) + "T09:00:00", "min": 40, "item": "الزكاة"},
        {"ts": day(0) + "T20:00:00", "min": 15, "item": "المعادلات"},
        {"ts": day(80) + "T20:00:00", "min": 90, "item": "المعادلات"},
    ]
    st["grades"] = {
        "fiqh": [
            {"s": 20, "m": 20, "w": 0, "t": "أ", "d": day(10)},
            {"s": 10, "m": 20, "w": 0, "t": "ب", "d": day(5)},
            {"s": 15, "m": 20, "w": 0, "t": "ج", "d": day(1)},
        ],
        "alg": [
            {"s": 16, "m": 20, "w": 0, "t": "", "d": day(6)},
            {"s": 17, "m": 20, "w": 0, "t": "", "d": day(2)},
        ],
        "empty": [{"s": 10, "m": 20, "w": 0, "t": "", "d": day(1)}],
    }
    plus.save(st)

    # ---------- /filecost
    rows = plus.file_cost_rows(None, 60)
    by = {r["sid"]: r for r in rows}
    check("مادتين", set(by) == {"fiqh", "alg"}, list(by))
    check("الفقه ٣ ملفات", by["fiqh"]["files"] == 3 and by["fiqh"]["min"] == 120, by["fiqh"])
    check("الفقه ٤٠ للملف", by["fiqh"]["avg"] == 40, by["fiqh"])
    check("الجبر جلسة واحدة في المدى", by["alg"]["min"] == 15 and by["alg"]["files"] == 1
          and by["alg"]["avg"] == 15, by["alg"])

    txt = plus.file_cost_text()
    check("عنوان التكلفة", "تكلفة الملف بالدقايق" in txt, txt[:200])
    check("فيه الفقه", "الفقه" in txt and "40" in txt, txt[:400])
    check("فيه الجبر", "الجبر" in txt, txt[:500])

    # ---------- /gradespread
    grows = plus.grade_spread_rows()
    gby = {r["sid"]: r for r in grows}
    check("مادة واحدة بدرجتين+", set(gby) == {"fiqh", "alg"}, list(gby))
    check("أعلى/أقل الفقه", gby["fiqh"]["best"] == 100 and gby["fiqh"]["worst"] == 50,
          gby["fiqh"])
    check("آخر الفقه", gby["fiqh"]["last"] == 75, gby["fiqh"])
    check("تفاوت الفقه", gby["fiqh"]["spread"] == 50, gby["fiqh"])
    check("تفاوت الجبر", gby["alg"]["spread"] == 5, gby["alg"])
    check("الترتيب بالتفاوت", grows[0]["sid"] == "fiqh", [r["sid"] for r in grows])

    gtxt = plus.grade_spread_text()
    check("عنوان التفاوت", "تفاوت درجاتك" in gtxt, gtxt[:200])
    check("فيه الفقه", "الفقه" in gtxt and "100" in gtxt, gtxt[:400])
    check("فيه التحذير", "فرق" in gtxt, gtxt[:600])

    # ---------- من الأوامر
    out = plus.handle_command("/filecost")
    check("أمر filecost", out and "تكلفة الملف بالدقايق" in out[0], (out or [None])[0])
    out = plus.handle_command("/تكلفة_الملف")
    check("العربي تكلفة", out and "تكلفة الملف بالدقايق" in out[0], (out or [None])[0])
    out = plus.handle_command("/gradespread")
    check("أمر gradespread", out and "تفاوت درجاتك" in out[0], (out or [None])[0])
    out = plus.handle_command("/تفاوت_درجاتي")
    check("العربي تفاوت", out and "تفاوت درجاتك" in out[0], (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه filecost", "/filecost" in h, "")
    check("الدليل فيه gradespread", "/gradespread" in h, "")
    check("مفيش تكرار", h.count("/filecost") == 1 and h.count("/gradespread") == 1, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات تكلفة الملف وتفاوت الدرجات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
