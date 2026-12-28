#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: امتحانات الأسبوع الجاي /examsweek (البوت الخاص).

    python yosefbot/tests/examsweek_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-ew-")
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
        {"k": "nahw", "n": "النحو", "items": [{"t": "المرفوعات"}]},
        {"k": "sarf", "n": "الصرف", "items": [{"t": "الأفعال"}]},
    ])
    today = plus.now_local().date()

    rows = plus.exams_week()
    check("مفيش امتحانات", rows == [], rows)
    txt = plus.exams_week_text()
    check("رسالة فاضية", "مفيش امتحانات في الأسبوع" in txt, txt[:150])

    # امتحان بكرة، وامتحان بعيد
    st = plus.load()
    st["exams"] = {"fiqh": (today + dt.timedelta(days=1)).isoformat(),
                   "nahw": (today + dt.timedelta(days=20)).isoformat()}
    plus.save(st)
    plus.mark("fiqh", "الوضوء")

    rows = plus.exams_week()
    check("واحد بس", len(rows) == 1, rows)
    check("الفقه", rows[0]["k"] == "fiqh", rows[0])
    check("بكرة", rows[0]["days"] == 1, rows[0])
    check("فاضل ١ ملف", rows[0]["left"] == 1, rows[0])

    txt = plus.exams_week_text()
    check("عنوان", "امتحانات الأسبوع الجاي" in txt, txt[:150])
    check("فيه بكرة", "بكرة" in txt, txt[:300])
    check("فيه الفاضل", "فاضل <b>1</b> ملف" in txt, txt[:400])
    check("مش فيه البعيد", "النحو" not in txt, txt[:400])
    check("فيه الأولوية", "الأولوية" in txt and "/examplan fiqh" in txt, txt[:500])

    # النهارده + خلصت الملفات
    st = plus.load()
    st["exams"] = {"fiqh": today.isoformat()}
    plus.save(st)
    plus.mark("fiqh", "الصلاة")
    txt = plus.exams_week_text()
    check("النهارده", "النهارده" in txt, txt[:300])
    check("خلصت الملفات", "ملفاتك خلصت" in txt, txt[:400])

    # امتحان عدّى
    st = plus.load()
    st["exams"] = {"fiqh": (today - dt.timedelta(days=2)).isoformat()}
    plus.save(st)
    rows = plus.exams_week()
    check("اللي عدّى مستبعد", rows == [], rows)

    # ---------- من الأوامر
    out = plus.handle_command("/examsweek")
    check("أمر examsweek", out and "امتحانات الأسبوع الجاي" in out[0], (out or [None])[0])
    out = plus.handle_command("/امتحانات_الأسبوع")
    check("العربي امتحانات_الأسبوع", out and "امتحانات الأسبوع الجاي" in out[0],
          (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه examsweek", "/examsweek" in h, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات امتحانات-الأسبوع ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
