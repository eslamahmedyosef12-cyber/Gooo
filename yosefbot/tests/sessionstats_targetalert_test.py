#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار إحصائيات جلساتي /sessionstats و أهدافي واقعيًا /targetalert (البوت الخاص).

    python yosefbot/tests/sessionstats_targetalert_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-st-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس %d" % i} for i in range(1, 4)]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس %d" % i} for i in range(1, 3)]},
    ])
    st = plus.load()
    st["sessions_log"] = []
    st["grades"] = {}
    st["targets"] = {}
    plus.save(st)

    # ---------- جلساتي
    s = plus.session_stats(30)
    check("مفيش جلسات", s["count"] == 0, s)
    text = plus.session_stats_text(30)
    check("النص بيطلب جلسة", "/focus 25" in text, text[:200])

    d = plus.dt.date.fromisoformat(plus.today())
    st = plus.load()
    st["sessions_log"] = [
        {"ts": plus.today() + "T09:00:00", "min": 25},
        {"ts": plus.today() + "T11:00:00", "min": 25},
        {"ts": (d - dt.timedelta(days=2)).isoformat() + "T18:00:00", "min": 50},
        {"ts": (d - dt.timedelta(days=40)).isoformat() + "T10:00:00", "min": 90},
    ]
    plus.save(st)

    s = plus.session_stats(30)
    check("٣ جلسات", s["count"] == 3, s)
    check("الإجمالي ١٠٠", s["total"] == 100, s)
    check("المتوسط ٣٣", abs(s["avg"] - 33.33) < 0.1, s)
    check("الأطول ٥٠", s["best"] == 50, s)
    check("يومين نشاط", s["days_active"] == 2, s)
    check("القديمة برّه", s["total"] == 100, s)

    text = plus.session_stats_text(30)
    check("النص فيه العدد", "3" in text, text[:300])
    check("النص فيه المتوسط", "متوسط الجلسة" in text, text)
    check("النص فيه الأطول", "أطول جلسة" in text, text)
    check("النص فيه نصيحة", "💡" in text, text)

    # ---------- أهدافي واقعيًا
    check("مفيش أهداف", plus.target_alerts() == [], plus.target_alerts())
    text = plus.target_alert_text()
    check("النص بيطلب هدف", "/target fiqh" in text, text[:200])

    # هدف مستحيل: درجات عالية وهدف ١٠٠
    plus.add_grade("fiqh", "19/20")
    plus.add_grade("fiqh", "19/20")
    plus.set_target("fiqh", 100)
    # هدف آمن: درجات عالية وهدف ٥٠
    plus.add_grade("alg", "18/20")
    plus.add_grade("alg", "18/20")
    plus.set_target("alg", 50)

    rows = plus.target_alerts()
    check("هدفين", len(rows) == 2, rows)
    check("المستحيل الأول", rows[0]["sid"] == "fiqh" and rows[0]["state"] == "impossible", rows[0])
    check("الآمن التاني", rows[1]["sid"] == "alg" and rows[1]["state"] == "safe", rows[1])
    check("محتاج أكتر من ١٠٠", rows[0]["needed"] > 100, rows[0])

    text = plus.target_alert_text()
    check("النص فيه التحذير", "⚠️" in text, text)
    check("النص فيه الفقه", "الفقه" in text, text)
    check("النص فيه السليم", "في السليم" in text, text)
    check("النص فيه اقتراح", "/target fiqh" in text, text)

    # هدف معتدل
    st = plus.load()
    st["targets"]["alg"] = 80
    plus.save(st)
    rows = plus.target_alerts()
    alg = [r for r in rows if r["sid"] == "alg"][0]
    check("الهدف المعتدل ok", alg["state"] == "ok" and 0 < alg["needed"] < 90, alg)

    # ---------- الأوامر
    res = plus.handle_command("/sessionstats")
    check("الأمر /sessionstats شغال", res and res[0] and "جلساتي" in res[0], (res or [None])[0])
    res = plus.handle_command("/targetalert")
    check("الأمر /targetalert شغال", res and res[0] and "أهداف درجاتك" in res[0],
          (res or [None])[0])

    hl = plus.help_text()
    for cmd in ("/sessionstats", "/targetalert"):
        check("الدليل فيه %s" % cmd, cmd in hl, hl[:200])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات إحصائيات الجلسات وأهداف الدرجات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
