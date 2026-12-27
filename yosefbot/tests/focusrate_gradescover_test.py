#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: جلساتك مقابل ملفاتك /focusrate + تغطية درجاتك /gradescover (البوت الخاص).

    python yosefbot/tests/focusrate_gradescover_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-fr-")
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
    check("مفيش جلسات", "مفيش جلسات" in plus.focus_rate_text(st), plus.focus_rate_text(st)[:150])
    check("تغطية فاضية", "المواد اللي فيها درجات" in plus.grades_cover_text(st),
          plus.grades_cover_text(st)[:150])

    # ---------- نزرع
    st = plus.load()
    st["sessions_log"] = [
        {"ts": day(0) + "T09:00:00", "min": 25, "item": "الوضوء"},
        {"ts": day(0) + "T11:00:00", "min": 25, "item": "الصلاة"},
        {"ts": day(2) + "T09:00:00", "min": 25, "item": "الزكاة"},
        {"ts": day(2) + "T11:00:00", "min": 25, "item": "المعادلات"},
        {"ts": day(90) + "T11:00:00", "min": 25, "item": "المعادلات"},
    ]
    st["items"] = {
        "fiqh::الوضوء": {"done": day(0)},
        "fiqh::الصلاة": {"done": day(0)},
        "alg::المعادلات": {"done": day(90)},
    }
    st["grades"] = {"fiqh": [{"s": 18, "m": 20, "w": 0, "t": "اختبار", "d": day(1)}]}
    plus.save(st)

    # ---------- /focusrate
    d = plus.focus_rate_stats(None, 30)
    check("عدد الجلسات", d["sessions"] == 4, d)
    check("الملفات", d["files"] == 2, d)
    check("أيام فيها جلسات", d["sess_days"] == 2, d)
    check("أيام فيها ملف خلص", d["both"] == 1, d)
    check("أحسن يوم", d["best"] and d["best"][1] == 2, d["best"])

    txt = plus.focus_rate_text()
    check("عنوان المعدل", "جلساتك مقابل ملفاتك" in txt, txt[:200])
    check("فيه النسبة", "50%" in txt, txt[:400])
    check("فيه جلسة لكل ملف", "كل <b>2.0</b> جلسة" in txt, txt[:400])
    check("فيه أحسن يوم", "أحسن يوم" in txt, txt[:600])

    # ---------- /gradescover
    rows = plus.grades_cover_rows()
    by = {r["sid"]: r for r in rows}
    check("مادتين", set(by) == {"fiqh", "alg"}, list(by))
    check("الفقه درجة واحدة", by["fiqh"]["grades"] == 1 and by["fiqh"]["files"] == 3, by["fiqh"])
    check("درجة كل ٣ ملفات", by["fiqh"]["per"] == 3.0, by["fiqh"])
    check("الجبر من غير درجات", by["alg"]["grades"] == 0 and by["alg"]["per"] is None, by["alg"])
    check("الترتيب: الأقل تغطية الأول", rows[0]["sid"] == "alg", [r["sid"] for r in rows])

    gtxt = plus.grades_cover_text()
    check("عنوان التغطية", "تغطية درجاتك" in gtxt, gtxt[:200])
    check("فيه الناقص", "من غير أي درجة" in gtxt, gtxt[:400])
    check("فيه الأمر", "/grade alg" in gtxt, gtxt[:600])
    check("فيه الفقه", "الفقه" in gtxt, gtxt[:500])

    # ---------- من الأوامر
    out = plus.handle_command("/focusrate")
    check("أمر focusrate", out and "جلساتك مقابل ملفاتك" in out[0], (out or [None])[0])
    out = plus.handle_command("/جلساتي_للملفات")
    check("العربي جلساتي للملفات", out and "جلساتك مقابل ملفاتك" in out[0], (out or [None])[0])
    out = plus.handle_command("/gradescover")
    check("أمر gradescover", out and "تغطية درجاتك" in out[0], (out or [None])[0])
    out = plus.handle_command("/تغطية_درجاتي")
    check("العربي تغطية درجاتي", out and "تغطية درجاتك" in out[0], (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه focusrate", "/focusrate" in h, "")
    check("الدليل فيه gradescover", "/gradescover" in h, "")
    check("مفيش تكرار", h.count("/focusrate") == 1 and h.count("/gradescover") == 1, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات معدل الجلسات وتغطية الدرجات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
