#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار كل نتايج امتحاناتك /results و خطتي والامتحانات /plancheck (البوت الخاص).

    python yosefbot/tests/results_plancheck_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-rp-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس %d" % i} for i in range(1, 5)]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس %d" % i} for i in range(1, 3)]},
    ])
    st = plus.load()
    st["exam_results"] = {}
    st["exams"] = {}
    st["items"] = {}
    plus.save(st)

    d = dt.date.fromisoformat(plus.today())

    # ---------- كل النتايج
    rows = plus.all_results()
    check("مفيش نتايج", rows == [], rows)
    text = plus.all_results_text()
    check("النص بيطلب نتيجة", "/examresult" in text, text[:200])

    plus.add_exam_result("fiqh", 15, 20)
    st = plus.load()
    st["exam_results"]["alg"] = [{"d": (d - dt.timedelta(days=10)).isoformat(), "s": 10, "m": 20}]
    plus.save(st)

    rows = plus.all_results()
    check("نتيجتين", len(rows) == 2, rows)
    check("الأحدث الأول", rows[0]["sid"] == "fiqh", rows)
    check("نسبة الفقه ٧٥", int(round(rows[0]["pct"])) == 75, rows[0])

    text = plus.all_results_text()
    check("النص فيه الفقه", "الفقه" in text, text)
    check("النص فيه المتوسط", "المتوسط" in text, text)
    check("النص فيه الاتجاه", "آخر نتيجتين" in text, text)

    # ---------- الخطة والامتحانات
    rows = plus.plan_conflicts()
    check("مفيش امتحانات", rows == [], rows)
    text = plus.plan_conflict_text()
    check("النص بيقول تمام", "مفيش مواد ليها امتحان" in text, text[:250])

    plus.set_exam("fiqh", (d + dt.timedelta(days=2)).isoformat())
    rows = plus.plan_conflicts()
    check("مادة واحدة", len(rows) == 1 and rows[0]["sid"] == "fiqh", rows)
    check("فاضل ٤ ملفات", rows[0]["left"] == 4, rows[0])
    check("محتاج ملفين/يوم", abs(rows[0]["need"] - 2.0) < 0.01, rows[0])

    text = plus.plan_conflict_text()
    check("النص فيه المادة", "الفقه" in text, text[:300])
    check("النص فيه محتاج", "محتاج" in text, text)
    check("النص فيه تحذير", ("⚠️" in text or "✅" in text), text)

    # خلص كل ملفات الفقه
    st = plus.load()
    for i in range(1, 5):
        st["items"][plus.key("fiqh", "درس %d" % i)] = {"done": plus.today()}
    plus.save(st)
    rows = plus.plan_conflicts()
    check("خلصت → مش في التعارض", all(r["sid"] != "fiqh" for r in rows), rows)

    # ---------- الأوامر
    res = plus.handle_command("/results")
    check("الأمر /results شغال", res and res[0] and "نتايج امتحاناتك" in res[0],
          (res or [None])[0])
    res = plus.handle_command("/plancheck")
    check("الأمر /plancheck شغال", res and res[0] and "خطتك والامتحانات" in res[0],
          (res or [None])[0])

    hl = plus.help_text()
    for cmd in ("/results", "/plancheck"):
        check("الدليل فيه %s" % cmd, cmd in hl, hl[:200])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات النتايج وتعارض الخطة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
