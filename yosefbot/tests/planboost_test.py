#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /planboost و /sleepdebtplan في البوت الخاص."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-pb-")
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

    txt = plus.plan_boost_text(plus.load())
    check("من غير متأخرات بيقول", "مفيش متأخرات" in txt, txt[:140])

    st = plus.load()
    st["plan_assigned"][plus.key("fiqh", "الصلاة")] = (d0 - dt.timedelta(days=2)).isoformat()
    st["plan_assigned"][plus.key("alg", "المعادلات")] = (d0 - dt.timedelta(days=1)).isoformat()
    st["exams"]["alg"] = (d0 + dt.timedelta(days=4)).isoformat()
    plus.save(st)

    d = plus.plan_boost(plus.load())
    check("لقى المتأخرات", d["total"] == 2, d)
    check("فيه مادتين", len(d["subjects"]) == 2, d["subjects"])
    check("الأيام على الامتحان", d["days"] == 4, d["days"])
    txt = plus.plan_boost_text(plus.load())
    check("النص فيه التوزيع", "وزّعت" in txt, txt[:200])
    check("النص فيه المواد", "الفقه" in txt and "الجبر" in txt, txt[:300])

    st = plus.load()
    moved = [k for k, day in (st.get("plan_assigned") or {}).items()
             if str(day)[:10] > d0.isoformat()]
    check("الخطة اتغيرت لأيام جاية", bool(moved), st.get("plan_assigned"))

    # دين النوم
    txt = plus.sleep_debt_plan_text(plus.load())
    check("من غير هدف نوم بيقول", "هدف نوم" in txt, txt[:160])

    st = plus.load()
    st["sleep_goal"] = 7.5
    for i in range(1, 6):
        st["sleep"][(d0 - dt.timedelta(days=i)).isoformat()] = 5.0
    plus.save(st)

    d = plus.sleep_debt_plan(plus.load())
    check("حسب الدين", d["owed"] > 0, d)
    check("حسب الليالي", d["days"] == 4, d["days"])
    check("الليلية أكتر من الهدف", d["per_night"] > d["goal"], d)
    txt = plus.sleep_debt_plan_text(plus.load())
    check("النص فيه الدين", "دين نوم" in txt, txt[:300])
    check("النص فيه الساعات", "كل ليلة" in txt, txt[:300])
    check("النص فيه الدقايق", "دقيقة" in txt, txt[:400])

    res = plus.handle_command("/planboost")
    check("أمر الرص شغال", bool(res and res[0]), (res[0][:60] if res else ""))
    res2 = plus.handle_command("/sleepdebtplan")
    check("أمر النوم شغال", bool(res2 and res2[0]), (res2[0][:60] if res2 else ""))

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات رص المتأخرات ودين النوم ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
