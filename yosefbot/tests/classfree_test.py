#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: أيامك الفاضية /classfree + أسئلة قديمة /doubtstale (البوت الخاص).

    python yosefbot/tests/classfree_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-cf-")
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

    # مفيش جدول → كل الأيام فاضية
    rows = plus.class_free_rows()
    check("٧ أيام فاضية", len(rows) == 7, len(rows))
    t = plus.class_free_text()
    check("فيه العنوان", "أيامك الفاضية" in t, t[:200])
    check("فيه تحذير", "مفيش فيها مذاكرة" in t, t[:600])

    # جدول فيه ٣ أيام حصص
    today_d = plus.now_local().date()
    busy_days = [d for d in plus.WEEK_ORDER if d != today_d.weekday()][:3]
    for d in busy_days:
        plus.class_add(plus.DAY_AR[d], 1, "fiqh")

    rows = plus.class_free_rows()
    check("٤ فاضية", len(rows) == 4, [r["d"] for r in rows])
    check("مفيش المزحوم", all(r["d"] not in busy_days for r in rows), rows)

    # مذاكرة في يوم فاضي
    free_d = rows[0]["d"]
    days = [today_d - dt.timedelta(days=b) for b in range(28)
            if (today_d - dt.timedelta(days=b)).weekday() == free_d]
    st = plus.load()
    st["minutes_by_day"] = {days[0].isoformat(): 40}
    plus.save(st)

    rows = plus.class_free_rows()
    mine = [r for r in rows if r["d"] == free_d][0]
    check("اتحسبت مذاكرة", mine["studied"] == 1, mine)
    check("٤ أسابيع", mine["total"] == 4, mine)

    t = plus.class_free_text()
    check("فيه النسبة", "%" in t, t[:500])

    # كل الأيام فيها حصص
    for d in plus.WEEK_ORDER:
        if d in busy_days:
            continue
        plus.class_add(plus.DAY_AR[d], 2, "alg")
    check("مفيش فاضي", "مفيش يوم فاضي" in plus.class_free_text())

    # أسئلة قديمة
    st = plus.load()
    st["doubts"] = [
        {"d": (today_d - dt.timedelta(days=20)).isoformat(), "sid": "fiqh",
         "q": "سؤال قديم جدًا", "done": ""},
        {"d": (today_d - dt.timedelta(days=10)).isoformat(), "sid": "alg",
         "q": "سؤال قديم", "done": ""},
        {"d": today_d.isoformat(), "sid": "fiqh", "q": "سؤال جديد", "done": ""},
        {"d": (today_d - dt.timedelta(days=30)).isoformat(), "sid": "fiqh",
         "q": "سؤال اتقفل", "done": today_d.isoformat()},
    ]
    plus.save(st)

    rows = plus.doubt_stale_rows(7)
    check("اتنين قديمين", len(rows) == 2, rows)
    check("الأقدم الأول", rows[0]["age"] == 20, rows[0])
    check("المقفول مش موجود", all("اتقفل" not in r["q"] for r in rows), rows)

    check("٤٠ يوم مفيش", plus.doubt_stale_rows(40) == [], plus.doubt_stale_rows(40))

    t = plus.doubt_stale_text()
    check("فيه العنوان", "أسئلة مستنية" in t, t[:200])
    check("فيه العدد", "2" in t and "سؤال قديم" in t, t[:600])
    check("فيه المدة", "20" in t, t[:600])

    t = plus.doubt_stale_text(15)
    check("١٥ يوم واحد", t.count("مستني <b>") == 1, t[:400])

    # مفيش قديم
    st = plus.load()
    st["doubts"] = [d for d in st["doubts"] if d["done"] or d["d"] == today_d.isoformat()]
    plus.save(st)
    check("مفيش قديم", "مفيش أسئلة قديمة" in plus.doubt_stale_text())

    # من الأوامر
    out = plus.handle_command("/classfree")
    check("أمر classfree", out and "أيامك الفاضية" in out[0], (out or [None])[0])
    out = plus.handle_command("/doubtstale")
    check("أمر doubtstale", out and "أسئلة مستنية" in out[0], (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه classfree", "/classfree" in h)
    check("الدليل فيه doubtstale", "/doubtstale" in h)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات أيامي-الفاضية ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
