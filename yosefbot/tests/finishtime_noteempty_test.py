#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: إمتى هتخلص /finishtime + ملفات من غير ملاحظة /noteempty (البوت الخاص).

    python yosefbot/tests/finishtime_noteempty_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-ft-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}, {"t": "الصلاة"}, {"t": "الزكاة"},
                                             {"t": "الحج"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}, {"t": "الدوال"}]},
    ])

    # ---------- فاضي
    st = plus.load()
    check("من غير نشاط", "لسه مفيش ملفات خلصتها" in plus.finish_time_text(st),
          plus.finish_time_text(st)[:150])
    check("كله عليه ملاحظة", "كل ملف خلصته عليه ملاحظة" in plus.note_empty_text(st),
          plus.note_empty_text(st)[:150])

    # ---------- نزرع
    st = plus.load()
    st["items"] = {
        "fiqh::الوضوء": {"done": day(6)},
        "fiqh::الصلاة": {"done": day(4)},
        "alg::المعادلات": {"done": day(2)},
    }
    st["notes"] = {"fiqh::الصلاة": "ملاحظة موجودة"}
    plus.save(st)

    rows, rate = plus.finish_time_rows(None, 30)
    by = {r["sid"]: r for r in rows}
    check("مادتين فاضلة", set(by) == {"fiqh", "alg"}, list(by))
    check("الفقه فاضل ٢", by["fiqh"]["left"] == 2, by["fiqh"])
    check("الجبر فاضل ١", by["alg"]["left"] == 1, by["alg"])
    check("فيه معدل", rate > 0, rate)
    check("فيه أيام متوقعة", by["fiqh"]["days"] is not None, by["fiqh"])

    txt = plus.finish_time_text()
    check("عنوان النهاية", "إمتى هتخلص كل مادة" in txt, txt[:200])
    check("فيه المعدل", "معدلك" in txt, txt[:300])
    check("فيه الفقه", "الفقه" in txt, txt[:400])
    check("فيه الفاضل", "فاضل" in txt, txt[:400])

    # ---------- ملفات من غير ملاحظة
    nr = plus.note_empty_rows()
    titles = [r["title"] for r in nr]
    check("ملفين من غير ملاحظة", len(nr) == 2, nr)
    check("الصلاة مستبعدة", "الصلاة" not in titles, titles)
    check("فيه الوضوء", "الوضوء" in titles, titles)
    check("الأقدم الأول", nr[0]["title"] == "الوضوء", nr[0])

    ntxt = plus.note_empty_text()
    check("عنوان الملاحظات", "ملفات خلصتها من غير ملاحظة" in ntxt, ntxt[:200])
    check("فيه العدد", "<b>2</b> ملف" in ntxt, ntxt[:300])
    check("فيه الأمر", "/noteadd" in ntxt, ntxt[:500])
    check("الأمر على الملف الصح", "/noteadd fiqh 1" in ntxt, ntxt[:500])

    # ---------- من الأوامر
    out = plus.handle_command("/finishtime")
    check("أمر finishtime", out and "إمتى هتخلص كل مادة" in out[0], (out or [None])[0])
    out = plus.handle_command("/امتى_هخلص")
    check("العربي نهاية", out and "إمتى هتخلص كل مادة" in out[0], (out or [None])[0])
    out = plus.handle_command("/noteempty")
    check("أمر noteempty", out and "ملفات خلصتها من غير ملاحظة" in out[0], (out or [None])[0])
    out = plus.handle_command("/ملفات_من_غير_ملاحظة")
    check("العربي ملاحظات", out and "ملفات خلصتها من غير ملاحظة" in out[0], (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه finishtime", "/finishtime" in h, "")
    check("الدليل فيه noteempty", "/noteempty" in h, "")
    check("مفيش تكرار", h.count("/finishtime") == 1 and h.count("/noteempty") == 1, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات وقت الخلاص والملفات من غير ملاحظة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
