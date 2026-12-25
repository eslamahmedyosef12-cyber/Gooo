#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار ترتيب موادك /subjectrank و تركيزك يوم بيوم /sessionsdaily (البوت الخاص).

    python yosefbot/tests/subjectrank_sessionsdaily_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-ss-")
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
    st["grades"] = {}
    st["sessions_log"] = []
    plus.save(st)

    # ---------- ترتيب المواد
    check("مفيش مواد", plus.subject_rank() == [], plus.subject_rank())
    text = plus.subject_rank_text()
    check("النص بيطلب درجة", "/grade fiqh" in text, text[:200])

    plus.add_grade("fiqh", "18/20")
    plus.add_grade("fiqh", "17/20")
    plus.add_grade("alg", "10/20")

    rows = plus.subject_rank()
    check("مادتين", len(rows) == 2, rows)
    check("الفقه الأول", rows[0]["sid"] == "fiqh", rows)
    check("متوسط الفقه ٨٨", int(round(rows[0]["avg"])) == 88, rows[0])
    check("أعلى/أقل", int(round(rows[0]["best"])) == 90 and int(round(rows[0]["worst"])) == 85,
          rows[0])
    check("الجبر أضعف", rows[-1]["sid"] == "alg", rows)

    text = plus.subject_rank_text()
    check("النص فيه الفقه", "الفقه" in text, text)
    check("النص فيه الفرق", "الفرق" in text, text)
    check("النص فيه target", "/target alg" in text, text)

    # ---------- تركيزك يوم بيوم
    rows = plus.sessions_daily(7)
    check("٧ أيام", len(rows) == 7, rows)
    check("كله صفر", all(r["min"] == 0 for r in rows), rows)
    text = plus.sessions_daily_text(7)
    check("النص بيطلب جلسة", "/focus 25" in text, text[:200])

    d = dt.date.fromisoformat(plus.today())
    st = plus.load()
    st["sessions_log"] = [
        {"ts": plus.today() + "T09:00:00", "min": 25},
        {"ts": plus.today() + "T11:00:00", "min": 25},
        {"ts": (d - dt.timedelta(days=2)).isoformat() + "T18:00:00", "min": 50},
    ]
    plus.save(st)

    rows = plus.sessions_daily(7)
    check("النهارده ٥٠", rows[-1]["min"] == 50, rows[-1])
    check("قبل يومين ٥٠", rows[-3]["min"] == 50, rows[-3])
    check("امبارح صفر", rows[-2]["min"] == 0, rows[-2])

    text = plus.sessions_daily_text(7)
    check("النص فيه الإجمالي", "الإجمالي" in text, text[:400])
    check("النص فيه ١٠٠", "100" in text, text)
    check("النص فيه البار", "█" in text, text)
    check("النص فيه يومين نشطين", "2" in text, text)

    # ---------- الأوامر
    res = plus.handle_command("/subjectrank")
    check("الأمر /subjectrank شغال", res and res[0] and "ترتيب موادك" in res[0],
          (res or [None])[0])
    res = plus.handle_command("/sessionsdaily")
    check("الأمر /sessionsdaily شغال", res and res[0] and "يوم بيوم" in res[0],
          (res or [None])[0])

    hl = plus.help_text()
    for cmd in ("/subjectrank", "/sessionsdaily"):
        check("الدليل فيه %s" % cmd, cmd in hl, hl[:200])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات ترتيب المواد وتركيز الأيام ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
