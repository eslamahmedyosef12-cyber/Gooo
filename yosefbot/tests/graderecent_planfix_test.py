#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار آخر درجاتك /graderecent و إعادة جدولة الخطة /planfix (البوت الخاص).

    python yosefbot/tests/graderecent_planfix_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-gp-")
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
    st["items"] = {}
    st["plan_assigned"] = {}
    plus.save(st)

    # ---------- آخر الدرجات
    check("مفيش درجات", plus.grade_recent() == [], plus.grade_recent())
    text = plus.grade_recent_text()
    check("النص بيطلب درجة", "/grade fiqh" in text, text[:200])

    plus.add_grade("fiqh", "18/20", "شهري")
    plus.add_grade("alg", "10/20", "واجب")
    plus.add_grade("fiqh", "15/20")

    rows = plus.grade_recent(7)
    check("٣ درجات", len(rows) == 3, rows)
    check("فيه اسم المادة", rows[0]["name"] in ("الفقه", "الجبر"), rows[0])
    check("فيه النسبة", 0 < rows[0]["pct"] <= 100, rows[0])

    text = plus.grade_recent_text()
    check("النص فيه النسبة", "%" in text, text[:300])
    check("النص فيه المتوسط", "المتوسط" in text, text)
    check("النص فيه أعلى وأقل", "أعلى" in text and "أقل" in text, text)
    check("النص فيه نصيحة للأقل", "/target" in text, text)

    # آخر ٢ بس
    check("الحد شغال", len(plus.grade_recent(2)) == 2, plus.grade_recent(2))

    # ---------- إعادة جدولة الخطة
    moved = plus.plan_fix()
    check("مفيش متأخرات", moved == [], moved)
    text = plus.plan_fix_text()
    check("النص بيقول نضيفة", "الخطة نضيفة" in text, text[:200])

    # نثبت ملفات في الخطة من ١٠ أيام
    st = plus.load()
    old = (dt.date.fromisoformat(plus.today()) - dt.timedelta(days=10)).isoformat()
    st["plan_assigned"] = {
        plus.key("fiqh", "درس 1"): old,
        plus.key("fiqh", "درس 2"): old,
        plus.key("alg", "درس 1"): plus.today(),
    }
    st["items"][plus.key("alg", "درس 1")] = {"done": plus.today()}
    plus.save(st)

    moved = plus.plan_fix()
    check("٢ اتنقلوا", len(moved) == 2, moved)
    st = plus.load()
    check("بقوا النهارده",
          st["plan_assigned"][plus.key("fiqh", "درس 1")] == plus.today(), st["plan_assigned"])
    check("المخلص مش اتنقل", plus.key("alg", "درس 1") in st["plan_assigned"], st["plan_assigned"])

    text = plus.plan_fix_text()
    check("مفيش حاجة تانية", "الخطة نضيفة" in text, text[:200])

    # نص فيه التفاصيل
    st = plus.load()
    st["plan_assigned"][plus.key("alg", "درس 2")] = old
    st["items"].pop(plus.key("alg", "درس 1"), None)
    plus.save(st)
    text = plus.plan_fix_text()
    check("النص فيه العدد", "رجّعت" in text, text[:300])
    check("النص فيه اسم المادة", "الجبر" in text or "الفقه" in text, text)

    # ---------- الأوامر
    res = plus.handle_command("/graderecent")
    check("الأمر /graderecent شغال", res and res[0] and "آخر درجاتك" in res[0],
          (res or [None])[0])
    res = plus.handle_command("/planfix")
    check("الأمر /planfix شغال", res and res[0] and "إعادة جدولة" in res[0],
          (res or [None])[0])

    hl = plus.help_text()
    for cmd in ("/graderecent", "/planfix"):
        check("الدليل فيه %s" % cmd, cmd in hl, hl[:200])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات آخر الدرجات وإعادة جدولة الخطة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
