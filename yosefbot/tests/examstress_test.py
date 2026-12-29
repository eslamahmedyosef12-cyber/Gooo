#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examstress و /exampredict في البوت الخاص."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-es-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}, {"t": "الصلاة"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}]},
    ])
    d0 = dt.date.fromisoformat(plus.today())

    txt = plus.exam_stress_text(plus.load())
    check("من غير امتحانات بيقول", "مفيش أيام امتحانات" in txt, txt[:160])

    st = plus.load()
    st["exams"]["fiqh"] = (d0 + dt.timedelta(days=2)).isoformat()
    # أيام قبل الامتحان (أسبوع الامتحان)
    for i in range(0, 3):
        day = (d0 + dt.timedelta(days=2) - dt.timedelta(days=i)).isoformat()
        st["sleep"][day] = 5.0
        st["mood"][day] = 2
        st["distractions"].append({"d": day, "t": day + "T20:00", "w": "تليفون", "m": 40})
    # أيام عادية
    for i in range(6, 12):
        day = (d0 - dt.timedelta(days=i)).isoformat()
        st["sleep"][day] = 8.0
        st["mood"][day] = 4
        st["distractions"].append({"d": day, "t": day + "T20:00", "w": "تليفون", "m": 10})
    plus.save(st)

    d = plus.exam_stress(plus.load())
    check("عدّ أيام الامتحانات", d["exam_days"] >= 1, d)
    check("نوم أقل في الامتحانات", d["ex_sleep"] < d["ot_sleep"], d)
    check("تشتت أكتر", d["ex_dist"] > d["ot_dist"], d)
    txt = plus.exam_stress_text(plus.load())
    check("بيقول النوم", "النوم" in txt, txt[:300])
    check("بيقول إنه بينام أقل", "بتنام أقل" in txt, txt[:400])
    check("بيقول التشتت", "بتتشتت أكتر" in txt, txt[:400])

    txt = plus.exam_predict_text(plus.load())
    check("من غير درجات بيقول محتاج", "محتاج درجات" in txt, txt[:200])

    plus.add_grade("fiqh", "15/20", name="اختبار", st=plus.load())
    plus.add_grade("fiqh", "16/20", name="اختبار", st=plus.load())
    st = plus.load()
    st["exam_results"]["fiqh"] = [{"d": (d0 - dt.timedelta(days=20)).isoformat(),
                                   "s": 12, "m": 20}]
    plus.save(st)

    rows = plus.exam_predict(plus.load())
    f = [r for r in rows if r["sid"] == "fiqh"][0]
    check("فيه توقع", f["base"] is not None, f)
    check("المدى منطقي", 0 <= f["low"] <= f["high"] <= 100, f)
    check("فيه امتحانات سابقة", f["n_exam"] == 1, f)
    txt = plus.exam_predict_text(plus.load())
    check("النص فيه المتوقع", "المتوقع" in txt, txt[:300])
    check("النص فيه تحذير", "مش وعد" in txt, txt[:400])

    res = plus.handle_command("/examstress")
    check("أمر الضغط شغال", bool(res and res[0]), (res[0][:60] if res else ""))
    res2 = plus.handle_command("/exampredict")
    check("أمر التوقع شغال", bool(res2 and res2[0]), (res2[0][:60] if res2 else ""))

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات ضغط الامتحان وتوقع الدرجة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
