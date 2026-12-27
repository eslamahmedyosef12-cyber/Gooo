#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: مواد من غير امتحان /exammissing + طول جلساتك /sessionavg (الخاص).

    python yosefbot/tests/exammissing_sessionavg_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-es-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}, {"t": "الصلاة"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}]},
    ])

    # ---------- الكل عنده امتحان
    st = plus.load()
    st["exams"] = {"fiqh": day(-10), "alg": day(-5)}
    plus.save(st)
    check("كلهم عندهم امتحان", "كل موادك ليها موعد" in plus.exam_missing_text(),
          plus.exam_missing_text()[:150])

    # ---------- مادة من غير امتحان
    st = plus.load()
    st["exams"] = {"fiqh": day(-10)}
    st["items"] = {"fiqh::الوضوء": {"done": day(2)}}
    plus.save(st)
    rows = plus.exam_missing_rows()
    check("الجبر ناقص", [r["sid"] for r in rows] == ["alg"], rows)
    check("عدد الملفات", rows[0]["files"] == 1, rows[0])

    txt = plus.exam_missing_text()
    check("عنوان الناقص", "مواد من غير موعد امتحان" in txt, txt[:200])
    check("فيه الجبر", "الجبر" in txt, txt[:400])
    check("فيه الأمر", "/exam alg" in txt, txt[:600])

    # ---------- طول الجلسات
    st = plus.load()
    st["sessions_log"] = [
        {"ts": day(0) + "T09:00:00", "min": 20, "sid": "fiqh", "item": "الوضوء"},
        {"ts": day(1) + "T09:00:00", "min": 40, "sid": "fiqh", "item": "الصلاة"},
        {"ts": day(2) + "T09:00:00", "min": 10, "item": "المعادلات"},
        {"ts": day(90) + "T09:00:00", "min": 100, "item": "المعادلات"},
    ]
    plus.save(st)

    rows = plus.session_avg_rows(None, 30)
    by = {r["sid"]: r for r in rows}
    check("مادتين", set(by) == {"fiqh", "alg"}, list(by))
    check("الفقه متوسط ٣٠", by["fiqh"]["avg"] == 30 and by["fiqh"]["n"] == 2, by["fiqh"])
    check("الجبر ١٠", by["alg"]["avg"] == 10, by["alg"])
    check("الأطول الأول", rows[0]["sid"] == "fiqh", rows)

    atxt = plus.session_avg_text()
    check("عنوان الطول", "طول جلساتك لكل مادة" in atxt, atxt[:200])
    check("فيه المتوسط", "30" in atxt, atxt[:400])
    check("فيه الأطول", "أطول تركيز" in atxt, atxt[:500])
    check("فيه الأقصر", "أقصر جلساتك" in atxt, atxt[:600])

    # ---------- من الأوامر
    out = plus.handle_command("/exammissing")
    check("أمر exammissing", out and "مواد من غير موعد امتحان" in out[0], (out or [None])[0])
    out = plus.handle_command("/مواد_من_غير_امتحان")
    check("العربي ناقص", out and "مواد من غير موعد امتحان" in out[0], (out or [None])[0])
    out = plus.handle_command("/sessionavg")
    check("أمر sessionavg", out and "طول جلساتك لكل مادة" in out[0], (out or [None])[0])
    out = plus.handle_command("/طول_جلساتي")
    check("العربي الطول", out and "طول جلساتك لكل مادة" in out[0], (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه exammissing", "/exammissing" in h, "")
    check("الدليل فيه sessionavg", "/sessionavg" in h, "")
    check("مفيش تكرار", h.count("/exammissing") == 1 and h.count("/sessionavg") == 1, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات المواعيد الناقصة وطول الجلسات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
