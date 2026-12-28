#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: تأملاتك أسبوع بأسبوع /journaltrend (البوت الخاص).

    python yosefbot/tests/journaltrend_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-jt-")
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
    plus.update_sections([{"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}]}])

    # فاضي
    t = plus.journal_trend_text()
    check("فاضي", "لسه مفيش بيانات" in t, t[:150])

    today_d = plus.now_local().date()
    this_monday = today_d - dt.timedelta(days=today_d.weekday())
    last_monday = this_monday - dt.timedelta(days=7)

    st = plus.load()
    st["journal"] = {
        plus.week_label(this_monday): "الأسبوع ده ذاكرت كويس بس محتاج أنظم وقتي",
        plus.week_label(last_monday): "كان أسبوع صعب",
    }
    st["minutes_by_day"] = {
        this_monday.isoformat(): 50,
        (this_monday + dt.timedelta(days=1)).isoformat(): 40,
        last_monday.isoformat(): 20,
    }
    st["items"] = {
        "fiqh::الوضوء": {"done": this_monday.isoformat() + " 20:10:00"},
        "fiqh::الصلاة": {"done": last_monday.isoformat()},
    }
    plus.save(st)

    rows = plus.journal_trend_rows(6)
    check("٦ أسابيع", len(rows) == 6, len(rows))
    check("الأسبوع ده أول", rows[0]["w"] == plus.week_label(this_monday), rows[0])
    check("تركيز الأسبوع ده ٩٠", rows[0]["focus"] == 90, rows[0])
    check("ملف واحد الأسبوع ده", rows[0]["files"] == 1, rows[0])
    check("فيه تأمل الأسبوع ده", rows[0]["reflected"] is True, rows[0])
    check("تركيز اللي فات ٢٠", rows[1]["focus"] == 20, rows[1])
    check("ملف اللي فات", rows[1]["files"] == 1, rows[1])
    check("من غير تأمل", rows[2]["reflected"] is False, rows[2])

    t = plus.journal_trend_text()
    check("فيه العنوان", "أسبوع بأسبوع" in t, t[:200])
    check("فيه علامة التأمل", "✅" in t, t[:400])
    check("فيه المقارنة", "أعلى من الأسبوع اللي فات" in t, t[:600])
    check("فيه أحسن أسبوع", "أحسن أسبوع" in t, t[:700])
    check("فيه الناقص", "من غير تأمل" in t, t[:800])

    # من الأمر
    out = plus.handle_command("/journaltrend")
    check("الأمر شغال", out and "أسبوع بأسبوع" in out[0], (out or [None])[0])

    # حالة التركيز أقل
    st = plus.load()
    st["minutes_by_day"] = {last_monday.isoformat(): 200}
    plus.save(st)
    t = plus.journal_trend_text()
    check("المقارنة بالعكس", "أقل من الأسبوع اللي فات" in t, t[:600])

    # مسح كل حاجة
    st = plus.load()
    st["journal"] = {}
    st["minutes_by_day"] = {}
    st["items"] = {}
    plus.save(st)
    check("رجعت فاضي", "لسه مفيش بيانات" in plus.journal_trend_text())

    h = plus.help_text()
    check("الدليل فيه journaltrend", "/journaltrend" in h)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات تأملاتي ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
