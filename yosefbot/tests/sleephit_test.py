#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /sleephit (التزامك بهدف النوم) + /subjplan (خطة الأسبوع لكل مادة)."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-shit-")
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
    t = plus.now_local().date()

    # ---------- ١) مفيش هدف نوم
    txt = plus.sleep_hit_text(plus.load())
    check("النص فيه حدد الهدف", "/sleepgoal 7.5" in txt, txt[:250])

    # ---------- ٢) هدف بدون بيانات
    st = plus.load()
    st["sleep_goal"] = 7.5
    plus.save(st)
    txt = plus.sleep_hit_text(plus.load())
    check("النص فيه مفيش ليالي", "مفيش ليالي مسجلة" in txt, txt[:300])

    # ---------- ٣) بيانات: ٣ ليالي، ٢ وصلوا الهدف
    d1 = (t - dt.timedelta(days=1)).isoformat()
    d2 = (t - dt.timedelta(days=2)).isoformat()
    d3 = (t - dt.timedelta(days=3)).isoformat()
    st = plus.load()
    st["sleep"] = {d1: 8.0, d2: 7.5, d3: 5.0}
    plus.save(st)

    d = plus.sleep_hit(plus.load())
    check("٣ ليالي", d["n"] == 3, d)
    check("٢ وصلوا", d["hit"] == 2, d)
    check("متوسط ٦.٨", d["avg"] == 6.8, d["avg"])

    txt = plus.sleep_hit_text(plus.load())
    check("النص فيه ٢ من ٣", "2</b> من <b>3" in txt, txt[:400])
    check("النص فيه ناقصك", "ناقصك" in txt, txt[:500])

    # ---------- ٤) نوم أكتر من الهدف
    st = plus.load()
    st["sleep"] = {d1: 9.0, d2: 9.0, d3: 8.5}
    plus.save(st)
    txt = plus.sleep_hit_text(plus.load())
    check("النص فيه بتنام أكتر", "بتنام أكتر" in txt, txt[:500])

    # ---------- ٥) خطة الأسبوع لكل مادة
    txt = plus.subj_plan_text(plus.load())
    check("نص فاضي للخطة", "/planauto" in txt, txt[:250])

    this_mon = t - dt.timedelta(days=t.weekday())
    st = plus.load()
    st["plan_assigned"] = {
        plus.key("fiqh", "الوضوء"): this_mon.isoformat(),
        plus.key("fiqh", "الصلاة"): (this_mon + dt.timedelta(days=1)).isoformat(),
        plus.key("alg", "المعادلات"): (this_mon + dt.timedelta(days=20)).isoformat(),
    }
    st["items"] = {plus.key("fiqh", "الوضوء"): {"done": this_mon.isoformat()}}
    st["subj_day"] = {"fiqh::%s" % this_mon.isoformat(): 45}
    st["subj_goal"] = {"fiqh": 120}
    plus.save(st)

    d = plus.subj_plan_rows(plus.load())
    check("مادة واحدة (الجبر بره الأسبوع)", len(d["rows"]) == 1, d["rows"])
    r = d["rows"][0]
    check("الفقه ملفين", r["planned"] == 2, r)
    check("واحد خلص", r["done"] == 1, r)
    check("واحد فاضل", r["left"] == 1, r)
    check("٤٥ دقيقة", r["min"] == 45, r)
    check("هدف ١٢٠", r["goal"] == 120, r)

    txt = plus.subj_plan_text(plus.load())
    check("النص فيه الفقه", "الفقه" in txt, txt[:400])
    check("النص فيه أكتر مادة", "أكتر مادة عليها شغل" in txt, txt[:500])

    # ---------- ٦) كل حاجة خلصت
    st = plus.load()
    st["items"] = {plus.key("fiqh", "الوضوء"): {"done": this_mon.isoformat()},
                   plus.key("fiqh", "الصلاة"): {"done": this_mon.isoformat()}}
    plus.save(st)
    txt = plus.subj_plan_text(plus.load())
    check("النص فيه خلصت", "خلصت" in txt, txt[:500])

    # ---------- ٧) الأوامر شغالة
    res = plus.handle_command("/sleephit")
    check("أمر النوم شغال", bool(res and res[0]), res)
    res2 = plus.handle_command("/subjplan")
    check("أمر الخطة شغال", bool(res2 and res2[0]), res2)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات هدف النوم وخطة المواد ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
