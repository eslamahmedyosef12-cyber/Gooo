#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار ترتيب مذاكرة الامتحان /examorder و خطة الأخطاء /missplan (البوت الخاص).

    python yosefbot/tests/examorder_missplan_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-em-")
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
    st["items"] = {}
    st["exams"] = {}
    st["misses"] = {}
    st["misses"] = []
    st["plan_assigned"] = {}
    plus.save(st)

    # ---------- ترتيب الامتحان
    near, rows = plus.exam_order()
    check("مفيش امتحان", near is None and rows == [], (near, rows))
    text = plus.exam_order_text()
    check("النص بيطلب امتحان", "/exam fiqh" in text, text[:200])

    exam_day = (plus.dt.date.fromisoformat(plus.today()) + dt.timedelta(days=3)).isoformat()
    plus.set_exam("fiqh", exam_day)
    near, rows = plus.exam_order()
    check("في امتحان", near is not None and near["k"] == "fiqh", near)
    check("٤ ملفات", len(rows) == 4, rows)

    # صعب الأول
    st = plus.load()
    st["items"][plus.key("fiqh", "درس 3")] = {"hard": True}
    plus.save(st)
    near, rows = plus.exam_order()
    check("الصعب الأول", rows[0]["title"] == "درس 3", rows)

    # المخلص مش بيظهر
    st = plus.load()
    st["items"][plus.key("fiqh", "درس 1")] = {"done": plus.today()}
    plus.save(st)
    near, rows = plus.exam_order()
    check("المخلص اتشال", all(r["title"] != "درس 1" for r in rows), rows)
    check("فاضل ٣", len(rows) == 3, rows)

    text = plus.exam_order_text()
    check("النص فيه المادة", "الفقه" in text, text)
    check("النص فيه صعب", "صعب" in text, text)
    check("النص فيه /done", "/done fiqh" in text, text)

    # كل الملفات خلصت
    st = plus.load()
    for i in range(1, 5):
        st["items"][plus.key("fiqh", "درس %d" % i)] = {"done": plus.today()}
    plus.save(st)
    text = plus.exam_order_text()
    check("خلصت → sprint", "/sprint" in text and "خلصت" in text, text[:250])

    # ---------- خطة الأخطاء
    text = plus.miss_plan_text()
    check("مفيش غلطات", "مفيش غلطات مسجلة" in text, text[:200])

    plus.add_miss("fiqh", "غفلة")
    plus.add_miss("fiqh", "غفلة")
    plus.add_miss("fiqh", "مش فاهم")
    plus.add_miss("alg", "نسيان")

    plan = plus.miss_plan()
    check("مادتين", len(plan) == 2, plan)
    check("الفقه الأول", plan[0]["sid"] == "fiqh", plan)
    check("السبب الغفلة", plan[0]["why"] == "غفلة", plan[0])
    check("٣ غلطات في الفقه", plan[0]["total"] == 3, plan[0])
    check("فيه نصيحة", bool(plan[0]["advice"]), plan[0])
    check("اسم المادة", plan[0]["name"] == "الفقه", plan[0])

    text = plus.miss_plan_text()
    check("النص فيه الفقه", "الفقه" in text, text)
    check("النص فيه السبب", "غفلة" in text, text)
    check("النص فيه خطوة", "/board" in text, text)

    # ---------- الأوامر
    res = plus.handle_command("/examorder")
    check("الأمر /examorder شغال", res and res[0] and "ترتيب مذاكرة" in res[0],
          (res or [None])[0])
    res = plus.handle_command("/missplan")
    check("الأمر /missplan شغال", res and res[0] and "خطة من أخطائك" in res[0],
          (res or [None])[0])

    hl = plus.help_text()
    for cmd in ("/examorder", "/missplan"):
        check("الدليل فيه %s" % cmd, cmd in hl, hl[:200])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات ترتيب الامتحان وخطة الأخطاء ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
