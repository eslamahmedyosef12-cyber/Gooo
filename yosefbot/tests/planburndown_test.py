#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /planburndown و /slipday في البوت الخاص."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-bd-")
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
    st = plus.load()
    txt = plus.plan_burndown_text(st)
    check("من غير امتحانات بيقول", "مفيش امتحانات" in txt, txt[:140])

    d0 = dt.date.fromisoformat(plus.today())
    st = plus.load()
    st.setdefault("exams", {})["fiqh"] = (d0 + dt.timedelta(days=6)).isoformat()
    plus.save(st)

    rows = plus.plan_burndown(plus.load())
    check("فيه صف للفقه", any(r["sid"] == "fiqh" for r in rows), rows)
    fiqh = [r for r in rows if r["sid"] == "fiqh"][0]
    check("عدّ الفايدل 3", fiqh["left"] == 3, fiqh)
    check("فاضل 6 أيام", fiqh["days"] == 6, fiqh["days"])
    check("محتاج 0.5 في اليوم", abs(fiqh["need"] - 0.5) < 0.01, fiqh["need"])

    # سجّل إنجاز 2 ملف في آخر أسبوعين
    st = plus.load()
    items = st.setdefault("items", {})
    items[plus.key("fiqh", "الوضوء")] = {"done": (d0 - dt.timedelta(days=1)).isoformat()}
    items[plus.key("fiqh", "الصلاة")] = {"done": (d0 - dt.timedelta(days=3)).isoformat()}
    plus.save(st)

    rows = plus.plan_burndown(plus.load())
    fiqh = [r for r in rows if r["sid"] == "fiqh"][0]
    check("حسب وتيرتك", fiqh["rate"] is not None and fiqh["rate"] > 0, fiqh.get("rate"))
    check("فاضل ملف واحد", fiqh["left"] == 1, fiqh["left"])
    txt = plus.plan_burndown_text(plus.load())
    check("بيقول محتاج في اليوم", "في اليوم" in txt, txt[:300])

    # أيام التأخير
    st = plus.load()
    st["plan_assigned"] = {
        plus.key("fiqh", "الوضوء"): (d0 - dt.timedelta(days=3)).isoformat(),
        plus.key("fiqh", "الصلاة"): (d0 - dt.timedelta(days=3)).isoformat(),
    }
    st["items"][plus.key("fiqh", "الصلاة")] = {"done": (d0 - dt.timedelta(days=1)).isoformat()}
    st["items"][plus.key("fiqh", "الوضوء")] = {"done": (d0 - dt.timedelta(days=3)).isoformat()}
    plus.save(st)
    days = plus.slip_day(plus.load())
    check("فيه بيانات أيام", bool(days), days)
    row = [r for r in days if r["wd"] == (d0 - dt.timedelta(days=3)).weekday()][0]
    check("واحد في وقته وواحد متأخر", row["on_time"] == 1 and row["late"] == 1, row)
    txt = plus.slip_day_text(plus.load())
    check("بيقول أنسب يوم", "أكتر يوم" in txt or "أحسن يوم" in txt, txt[:300])

    res = plus.handle_command("/planburndown")
    check("الأمر شغال", bool(res and res[0]), (res[0][:60] if res else ""))
    res2 = plus.handle_command("/slipday")
    check("أمر الأيام شغال", bool(res2 and res2[0]), (res2[0][:60] if res2 else ""))

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات حرق الخطة وأيام التأخير ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
