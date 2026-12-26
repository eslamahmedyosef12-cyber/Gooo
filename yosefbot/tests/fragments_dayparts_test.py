#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: جلساتك القصيرة /fragments + أجزاء يومك /dayparts (البوت الخاص).

    python yosefbot/tests/fragments_dayparts_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-fd-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}]},
    ])

    # ---------- حالة فاضية
    st = plus.load()
    check("قصيرة فاضية", "مفيش جلسات" in plus.fragments_text(st), plus.fragments_text(st)[:150])
    check("أجزاء فاضية", "مفيش جلسات" in plus.dayparts_text(st), plus.dayparts_text(st)[:150])

    # ---------- نزرع جلسات
    st = plus.load()
    st["sessions_log"] = [
        {"ts": day(0) + "T08:00:00", "min": 30, "item": "الوضوء"},
        {"ts": day(0) + "T14:00:00", "min": 5, "item": "الوضوء"},
        {"ts": day(1) + "T20:00:00", "min": 25, "item": "الوضوء"},
        {"ts": day(1) + "T23:00:00", "min": 8, "item": "الوضوء"},
        {"ts": day(0) + "T02:00:00", "min": 12, "item": "الوضوء"},
        {"ts": day(40) + "T10:00:00", "min": 60, "item": "الوضوء"},
    ]
    plus.save(st)

    # ---------- /fragments
    f = plus.fragment_stats(None, 30)
    check("عدد الجلسات", f["total"] == 5, f)
    check("القصيرة", f["short_n"] == 2 and f["short_min"] == 13, f)
    check("الطويلة", f["long_n"] == 3 and f["long_min"] == 67, f)
    check("المتوسط", f["avg"] == 16, f)

    txt = plus.fragments_text()
    check("عنوان قصيرة", "جلساتك القصيرة" in txt, txt[:200])
    check("فيه النسبة", "40%" in txt, txt[:400])
    check("فيه المتوسط", "16" in txt, txt[:300])
    check("فيه النصيحة", "/focus 25" in txt or "/sprint" in txt, txt[:700])

    # ---------- /dayparts
    rows = plus.daypart_rows(None, 30)
    by = {r[0]: (r[1], r[2]) for r in rows}
    parts = [r[0] for r in rows]
    check("٤ أجزاء", len(rows) == 4, parts)
    check("الصبح", by[parts[0]][0] == 30, by)
    check("الضهر", by[parts[1]][0] == 5, by)
    check("بالليل", by[parts[2]][0] == 25, by)
    check("بعد نص الليل", by[parts[3]][0] == 20, by)
    check("الجلسة القديمة مستبعدة", sum(r[1] for r in rows) == 80, rows)

    dtext = plus.dayparts_text()
    check("عنوان أجزاء", "أجزاء يومك" in dtext, dtext[:200])
    check("فيه الإجمالي", "80" in dtext, dtext[:300])
    check("فيه أحسن وقت", "أكتر وقت بتذاكر فيه" in dtext and parts[2] in dtext, dtext[:600])

    # ---------- من الأوامر
    out = plus.handle_command("/fragments")
    check("أمر fragments", out and "جلساتك القصيرة" in out[0], (out or [None])[0])
    out = plus.handle_command("/جلساتي_القصيرة")
    check("العربي قصيرة", out and "جلساتك القصيرة" in out[0], (out or [None])[0])
    out = plus.handle_command("/dayparts")
    check("أمر dayparts", out and "أجزاء يومك" in out[0], (out or [None])[0])
    out = plus.handle_command("/أجزاء_يومي")
    check("العربي أجزاء", out and "أجزاء يومك" in out[0], (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه fragments", "/fragments" in h, "")
    check("الدليل فيه dayparts", "/dayparts" in h, "")
    check("مفيش تكرار fragments", h.count("/fragments") == 1, h.count("/fragments"))

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الجلسات القصيرة وأجزاء اليوم ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
