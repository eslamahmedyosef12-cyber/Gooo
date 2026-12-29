#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /targetpace و /srsplan في البوت الخاص."""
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}]},
    ])
    st = plus.load()

    txt = plus.target_pace_text(st)
    check("من غير أهداف بيقول", "مفيش أهداف" in txt, txt[:120])

    plus.set_target("fiqh", "90", st=plus.load()) if hasattr(plus, "set_target") else None
    st = plus.load()
    st.setdefault("targets", {})["fiqh"] = 90
    plus.save(st)
    txt = plus.target_pace_text(plus.load())
    check("من غير درجات بيقول محتاج درجات", "محتاج درجات الأول" in txt, txt[:200])

    d0 = dt.date.fromisoformat(plus.today())
    for i, g in enumerate(["14/20", "15/20"]):
        plus.add_grade("fiqh", g, name="اختبار", st=plus.load())
    st = plus.load()
    for r in (st.get("grades") or {}).get("fiqh") or []:
        r["d"] = (d0 - dt.timedelta(days=1)).isoformat()
    st.setdefault("exams", {})["fiqh"] = (d0 + dt.timedelta(days=14)).isoformat()
    plus.save(st)

    st = plus.load()
    rows = plus.target_pace(st)
    check("فيه صف للفقه", any(r["sid"] == "fiqh" for r in rows), rows)
    fiqh = [r for r in rows if r["sid"] == "fiqh"][0]
    check("حسب الفرق", fiqh["gap"] is not None and fiqh["gap"] > 0, fiqh)
    check("حسب الوتيرة الأسبوعية", fiqh["per_week"] is not None and fiqh["per_week"] > 0, fiqh)
    check("فاضل 14 يوم", fiqh["days"] == 14, fiqh["days"])

    txt = plus.target_pace_text(st)
    check("بيعرض النقطة في الأسبوع", "نقطة كل أسبوع" in txt, txt[:300])
    check("بيعرض الأيام الفاضلة", "فاضل 14 يوم" in txt, txt[:300])

    # هدف اتحقق
    st = plus.load()
    st["targets"]["alg"] = 50
    plus.save(st)
    plus.add_grade("alg", "18/20", name="اختبار", st=plus.load())
    txt = plus.target_pace_text(plus.load())
    check("الهدف اللي اتحقق أخضر", "فوق هدفك" in txt, txt[:300])

    # البطاقات قبل الامتحان
    txt = plus.srs_plan_text(plus.load())
    check("بيشوف الامتحان", "الفقه" in txt, txt[:200])
    st = plus.load()
    st.setdefault("notes", {})["fiqh::الوضوء"] = "ملاحظة"
    st.setdefault("notes_srs", {})["fiqh::الوضوء"] = {
        "due": (d0 - dt.timedelta(days=2)).isoformat(), "reps": 1,
        "last": (d0 - dt.timedelta(days=5)).isoformat()}
    plus.save(st)
    rows = plus.srs_plan(plus.load())
    fiqh_row = [r for r in rows if r["sid"] == "fiqh"][0]
    check("عدّ البطاقة", fiqh_row["cards"] == 1, fiqh_row)
    check("مستحقة قبل الامتحان", fiqh_row["due_before"] == 1, fiqh_row)
    check("متأخرة", fiqh_row["overdue"] == 1, fiqh_row)
    txt = plus.srs_plan_text(plus.load())
    check("بيقول المتأخرة", "متأخرة عن موعدها" in txt, txt[:300])
    check("بيقول المعدل اليومي", "كل يوم" in txt, txt[:300])

    res = plus.handle_command("/targetpace")
    check("الأمر شغال", bool(res and res[0]), (res[0][:60] if res else ""))
    res2 = plus.handle_command("/srsplan")
    check("أمر البطاقات شغال", bool(res2 and res2[0]), (res2[0][:60] if res2 else ""))

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات الوتيرة والبطاقات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
