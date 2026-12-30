#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /planover (المتأخر عن الخطة) + /distractcost (تكلفة المشتتات)."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-over-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}, {"t": "الصلاة"}, {"t": "الزكاة"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}]},
    ])
    t = plus.now_local().date()

    # ---------- ١) مفيش متأخر
    check("مفيش متأخر", plus.plan_overdue(plus.load()) == [], plus.plan_overdue(plus.load()))
    txt = plus.plan_overdue_text(plus.load())
    check("النص مفيش", "مفيش حاجة فاتت" in txt, txt[:200])

    # ---------- ٢) متأخرات
    st = plus.load()
    st["plan_assigned"] = {
        plus.key("fiqh", "الوضوء"): (t - dt.timedelta(days=5)).isoformat(),
        plus.key("fiqh", "الصلاة"): (t - dt.timedelta(days=2)).isoformat(),
        plus.key("alg", "المعادلات"): t.isoformat(),
        plus.key("fiqh", "الزكاة"): (t - dt.timedelta(days=9)).isoformat(),
    }
    st["items"] = {plus.key("fiqh", "الزكاة"): {"done": (t - dt.timedelta(days=9)).isoformat()}}
    plus.save(st)

    rows = plus.plan_overdue(plus.load())
    check("٢ متأخرين", len(rows) == 2, rows)
    check("الأقدم الأول", rows[0]["title"] == "الوضوء", rows[0])
    check("متأخر ٥ أيام", rows[0]["late"] == 5, rows[0])
    check("اسم المادة", rows[0]["name"] == "الفقه", rows[0])

    txt = plus.plan_overdue_text(plus.load())
    check("النص فيه العدد", "2</b> ملف فات" in txt, txt[:300])
    check("النص فيه الوضوء", "الوضوء" in txt, txt[:400])

    # ---------- ٣) إعادة الجدولة
    n = plus.plan_reschedule(3, plus.load())
    check("٢ اتعاد جدولتهم", n == 2, n)
    check("بقى مفيش متأخر", plus.plan_overdue(plus.load()) == [], plus.plan_overdue(plus.load()))
    st = plus.load()
    for k in (plus.key("fiqh", "الوضوء"), plus.key("fiqh", "الصلاة")):
        day = st["plan_assigned"].get(k, "")
        check("يوم جديد لـ %s" % k, day > t.isoformat(), day)
    check("سجل الخطة اتحدث", bool(st.get("plan_log")), st.get("plan_log"))

    # ---------- ٤) تكلفة المشتتات
    txt = plus.distract_cost_text(plus.load())
    check("نص مفيش مشتتات", "/distract" in txt, txt[:250])

    st = plus.load()
    st["distractions"] = [
        {"d": t.isoformat(), "t": t.isoformat() + "T18:00:00", "w": "تليفون", "m": 20},
        {"d": t.isoformat(), "t": t.isoformat() + "T19:00:00", "w": "تليفون", "m": 15},
        {"d": (t - dt.timedelta(days=1)).isoformat(), "t": "", "w": "أصحاب", "m": 40},
        {"d": (t - dt.timedelta(days=40)).isoformat(), "t": "", "w": "قديم", "m": 90},
    ]
    plus.save(st)

    d = plus.distract_cost(plus.load())
    check("سببين", len(d["rows"]) == 2, d["rows"])
    check("٧٥ دقيقة", d["total"] == 75, d)
    check("٣ مرات", d["sessions"] == 3, d)
    check("أصحاب الأول (٤٠)", d["rows"][0]["why"] == "أصحاب", d["rows"])
    check("التليفون ٣٥", [r for r in d["rows"] if r["why"] == "تليفون"][0]["min"] == 35, d["rows"])

    txt = plus.distract_cost_text(plus.load())
    check("النص فيه المجموع", "75" in txt, txt[:400])
    check("النص فيه أكبر سبب", "أكبر سبب" in txt, txt[:500])

    # ---------- ٥) الأوامر شغالة
    res = plus.handle_command("/planover")
    check("أمر المتأخر شغال", bool(res and res[0]), res)
    res2 = plus.handle_command("/distractcost")
    check("أمر المشتتات شغال", bool(res2 and res2[0]), res2)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات المتأخر عن الخطة وتكلفة المشتتات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
