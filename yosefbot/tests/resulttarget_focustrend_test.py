#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار نتايجك مقابل أهدافك /resulttarget و تركيزك أسبوع بأسبوع /focustrend (البوت الخاص).

    python yosefbot/tests/resulttarget_focustrend_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-rt-")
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
    st["targets"] = {}
    st["exam_results"] = {}
    st["sessions_log"] = []
    plus.save(st)

    d = dt.date.fromisoformat(plus.today())

    # ---------- النتايج مقابل الأهداف
    rows = plus.result_targets()
    check("مفيش أهداف", rows == [], rows)
    text = plus.result_target_text()
    check("النص بيطلب هدف", "/target fiqh" in text, text[:200])

    plus.set_target("fiqh", 90)
    plus.set_target("alg", 60)
    plus.add_exam_result("fiqh", 15, 20)   # ٧٥٪ — تحت الهدف
    plus.add_exam_result("alg", 16, 20)    # ٨٠٪ — فوق الهدف

    rows = plus.result_targets()
    by = {r["sid"]: r for r in rows}
    check("مادتين", len(rows) == 2, rows)
    check("الفقه ٧٥", int(round(by["fiqh"]["avg"])) == 75, by["fiqh"])
    check("الفقه فاضل -١٥", int(round(by["fiqh"]["gap"])) == -15, by["fiqh"])
    check("الجبر +٢٠", int(round(by["alg"]["gap"])) == 20, by["alg"])
    check("الأقل أول", rows[0]["sid"] == "fiqh", rows)

    text = plus.result_target_text()
    check("النص فيه الفقه", "الفقه" in text, text)
    check("النص فيه تحت الهدف", "تحت الهدف" in text, text)
    check("النص فيه الأمر", "/examresult fiqh" in text, text)

    # ---------- تركيزك أسبوع بأسبوع
    rows = plus.focus_trend(4)
    check("٤ أسابيع", len(rows) == 4, rows)
    check("كله صفر", all(r["min"] == 0 for r in rows), rows)
    text = plus.focus_trend_text(4)
    check("النص بيطلب جلسة", "/focus 25" in text, text[:200])

    st = plus.load()
    st["sessions_log"] = [
        {"ts": plus.today() + "T09:00:00", "min": 50},
        {"ts": (d - dt.timedelta(days=1)).isoformat() + "T10:00:00", "min": 30},
        {"ts": (d - dt.timedelta(days=8)).isoformat() + "T10:00:00", "min": 20},
    ]
    plus.save(st)

    rows = plus.focus_trend(4)
    check("الأسبوع ده ٨٠", rows[0]["min"] == 80, rows[0])
    check("جلسة ٢", rows[0]["sessions"] == 2, rows[0])
    check("الأسبوع اللي فات ٢٠", rows[1]["min"] == 20, rows[1])

    text = plus.focus_trend_text(4)
    check("النص فيه الإجمالي", "80" in text, text[:400])
    check("النص فيه الزيادة", "زاد" in text, text)
    check("النص فيه البار", "█" in text, text)

    # ---------- الأوامر
    res = plus.handle_command("/resulttarget")
    check("الأمر /resulttarget شغال", res and res[0] and "نتايجك مقابل أهدافك" in res[0],
          (res or [None])[0])
    res = plus.handle_command("/focustrend")
    check("الأمر /focustrend شغال", res and res[0] and "أسبوع بأسبوع" in res[0],
          (res or [None])[0])

    hl = plus.help_text()
    for cmd in ("/resulttarget", "/focustrend"):
        check("الدليل فيه %s" % cmd, cmd in hl, hl[:200])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات النتايج مقابل الأهداف واتجاه التركيز ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
