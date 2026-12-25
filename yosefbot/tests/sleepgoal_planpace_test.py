#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: هدف النوم /sleepgoal + إيقاع الخطة /planpace (البوت الخاص).

    python yosefbot/tests/sleepgoal_planpace_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-sg-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس %d" % i} for i in range(1, 6)]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس %d" % i} for i in range(1, 4)]},
    ])
    st = plus.load()
    td = plus.now_local().date()
    iso = lambda i: (td + dt.timedelta(days=i)).isoformat()  # noqa: E731

    # ---------- هدف النوم
    check("من غير هدف", "مفيش هدف نوم" in plus.sleep_goal_text(st),
          plus.sleep_goal_text(st)[:200])
    ok, msg = plus.set_sleep_goal("abc", st=st)
    check("نص مرفوض", ok is False, msg)
    ok, msg = plus.set_sleep_goal("20", st=st)
    check("٢٠ ساعة مرفوضة", ok is False, msg)
    ok, msg = plus.set_sleep_goal("7,5", st=st)
    check("هدف ٧.٥ اتظبط", ok is True and plus.sleep_goal(plus.load()) == 7.5, msg)

    st = plus.load()
    plus.add_sleep("8", st=st, day=iso(-1))
    plus.add_sleep("6", st=st, day=iso(-2))
    plus.add_sleep("7.5", st=st, day=iso(-3))
    st = plus.load()

    d = plus.sleep_goal_stats(14, st)
    check("٣ ليالي مسجلة", d["logged"] == 3, d["logged"])
    check("ليلتين وصلوا الهدف", d["hit"] == 2, d["hit"])
    check("ليلة قصيرة واحدة", d["short"] == 1, d["short"])
    check("المتوسط ٧.٢", abs(d["avg"] - (21.5 / 3.0)) < 1e-9, d["avg"])
    check("النسبة ٦٧٪", d["pct"] == 67, d["pct"])

    txt = plus.sleep_goal_text(st)
    check("النص فيه الهدف", "7.5" in txt, txt[:300])
    check("النص فيه الوصول", "وصّلت الهدف" in txt, txt[:400])
    check("النص فيه الليالي القصيرة", "ليالي قصيرة" in txt, txt[:500])

    ok, msg = plus.set_sleep_goal("0", st=st)
    check("إلغاء الهدف", ok is True and plus.sleep_goal(plus.load()) == 0, msg)

    # ---------- إيقاق الخطة
    st = plus.load()
    check("من غير ملفات في الخطة", "مفيش ملفات مفتوحة" in plus.plan_pace_text(st),
          plus.plan_pace_text(st)[:200])

    st["plan_assigned"] = {
        "fiqh::درس 1": iso(-6), "fiqh::درس 2": iso(-6),
        "fiqh::درس 3": iso(-4), "alg::درس 1": iso(-3),
    }
    st["items"] = {
        "fiqh::درس 1": {"done": iso(-5)},   # يوم
        "fiqh::درس 2": {"done": iso(-3)},   # ٣ أيام
        "fiqh::درس 3": {},                  # مفتوح
        "alg::درس 1": {},                   # مفتوح
        "alg::درس 2": {},                   # مفتوح (مش في الخطة)
    }
    st["exams"] = {"fiqh": iso(5), "alg": iso(30)}
    plus.save(st)
    st = plus.load()

    d = plus.plan_pace(st)
    check("٢ ملفين مفتوحين في الخطة", d["left"] == 2, d["left"])
    check("أقرب امتحان الفقه", d["exam"] and d["exam"]["sid"] == "fiqh", d["exam"])
    check("فاضل ٥ أيام", d["exam"] and d["exam"]["days"] == 5, d["exam"])
    check("محتاج ٠.٤ ملف/يوم", abs(d["need"] - 0.4) < 1e-9, d["need"])
    check("متوسط الملف يومين", abs(d["avg_days"] - 2.0) < 1e-9, d["avg_days"])
    check("إيقاعك ٠.٥ ملف/يوم", abs(d["rate"] - 0.5) < 1e-9, d["rate"])

    txt = plus.plan_pace_text(st)
    check("النص فيه المطلوب", "محتاج" in txt, txt[:400])
    check("النص فيه إيقاعك", "إيقاعك" in txt, txt[:500])
    check("النص فيه كفاية", "كفاية" in txt, txt[:600])

    st["exams"] = {"fiqh": iso(1)}
    plus.save(st)
    st = plus.load()
    d = plus.plan_pace(st)
    check("امتحان بكرة: محتاج ٢", abs(d["need"] - 2.0) < 1e-9, d["need"])
    txt = plus.plan_pace_text(st)
    check("النص بيحذر من التأخير", "أبطأ من المطلوب" in txt, txt[:600])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات هدف النوم وإيقاع الخطة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
