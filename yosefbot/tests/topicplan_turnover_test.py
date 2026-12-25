#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: خطة المواضيع /topicplan + سرعة الخطة /turnover (البوت الخاص).

    python yosefbot/tests/topicplan_turnover_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-tp-")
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
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس %d" % i} for i in range(1, 4)]},
    ])
    st = plus.load()
    td = plus.now_local().date()
    iso = lambda i: (td + dt.timedelta(days=i)).isoformat()  # noqa: E731

    # ---------- خطة المواضيع
    check("من غير مواضيع", "مفيش مواضيع ضعيفة" in plus.topic_plan_text(7, st),
          plus.topic_plan_text(7, st)[:200])

    st["topics"] = {
        "fiqh": {"الوضوء": {"c": 2, "d": iso(0)}, "الصلاة": {"c": 3, "d": iso(0)},
                 "الزكاة": {"c": 5, "d": iso(0)}},
        "alg": {"المعادلات": {"c": 1, "d": iso(0)}, "الكسر": {"c": 2, "d": iso(0)}},
    }
    st["exams"] = {"alg": iso(3)}
    plus.save(st)
    st = plus.load()

    p = plus.topic_plan(7, st)
    check("٤ مواضيع ضعيفة (بدون المتقن)", p["total"] == 4, p["total"])
    check("٧ أيام في الخطة", len(p["rows"]) == 7, len(p["rows"]))
    check("أول يوم فيه موضوعين", len(p["rows"][0]["items"]) == 2, p["rows"][0])
    check("الأولوية للأضعف والأقرب للامتحان",
          p["rows"][0]["items"][0]["title"] == "المعادلات", p["rows"][0]["items"][0])
    check("اليوم التالت فاضي", p["rows"][2]["items"] == [], p["rows"][2])

    txt = plus.topic_plan_text(7, st)
    check("النص فيه العدد", "4" in txt, txt[:300])
    check("النص فيه موضوع", "الوضوء" in txt, txt[:500])

    # ---------- سرعة الخطة
    check("من غير ملفات مخلّصة", "مفيش ملفات خلصتها" in plus.turnover_text(30, st),
          plus.turnover_text(30, st)[:200])

    st["plan_assigned"] = {
        "fiqh::درس 1": iso(-10), "fiqh::درس 2": iso(-8),
        "alg::درس 1": iso(-3), "alg::درس 2": iso(-2),
    }
    st["items"] = {
        "fiqh::درس 1": {"done": iso(-6)},   # ٤ أيام
        "fiqh::درس 2": {"done": iso(-1)},   # ٧ أيام
        "alg::درس 1": {"done": iso(-2)},    # يوم واحد
        "alg::درس 2": {},                   # لسه مخلصش
    }
    plus.save(st)
    st = plus.load()

    d = plus.plan_turnover(30, st)
    check("٣ ملفات مخلّصة", d["n"] == 3, d["n"])
    check("المتوسط ٤ أيام", abs(d["avg"] - 4.0) < 1e-9, d["avg"])
    rows = {r["sid"]: r for r in d["rows"]}
    check("الفقه أبطأ (٥.٥)", abs(rows["fiqh"]["avg"] - 5.5) < 1e-9, rows.get("fiqh"))
    check("الجبر أسرع (١)", abs(rows["alg"]["avg"] - 1.0) < 1e-9, rows.get("alg"))
    check("أطول ملف ٧ أيام", rows["fiqh"]["max"] == 7, rows["fiqh"])
    check("الملف اللي مخلصش مش محسوب", rows["alg"]["n"] == 1, rows["alg"])

    txt = plus.turnover_text(30, st)
    check("النص فيه المتوسط", "متوسط" in txt, txt[:300])
    check("النص فيه الفقه", "الفقه" in txt, txt[:500])

    st["plan_assigned"] = {"fiqh::درس 3": iso(-40)}
    st["items"] = {"fiqh::درس 3": {"done": iso(-1)}}
    plus.save(st)
    st = plus.load()
    check("الملف القديم اللي خلص النهارده بيتحسب", plus.plan_turnover(30, st)["n"] == 1,
          plus.plan_turnover(30, st)["n"])
    check("وعدّته ٣٩ يوم", abs(plus.plan_turnover(30, st)["avg"] - 39.0) < 1e-9,
          plus.plan_turnover(30, st)["avg"])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات خطة المواضيع وسرعة الخطة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
