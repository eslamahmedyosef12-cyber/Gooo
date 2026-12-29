#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examafter و /weekclose في البوت الخاص."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-ea-")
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

    res = plus.exam_after_text("fiqh")
    check("من غير امتحان بيقول", "مفيش امتحان" in res, res[:120])
    res = plus.exam_after_text("xxx")
    check("مادة غلط مرفوضة", "مش موجودة" in res, res[:120])

    st = plus.load()
    st["exams"]["fiqh"] = (d0 + dt.timedelta(days=5)).isoformat()
    plus.save(st)
    res = plus.exam_after_text("fiqh")
    check("امتحان لسه جاي مرفوض", "لسه بعد 5 يوم" in res, res[:140])

    st = plus.load()
    st["exams"]["fiqh"] = (d0 - dt.timedelta(days=1)).isoformat()
    st["exams"]["alg"] = (d0 + dt.timedelta(days=10)).isoformat()
    st["items"][plus.key("fiqh", "الوضوء")] = {"done": d0.isoformat()}
    plus.save(st)

    res = plus.exam_after_text("fiqh")
    check("اتشال الامتحان", "شلت الامتحان" in res, res[:200])
    st = plus.load()
    check("الامتحان مش موجود", "fiqh" not in (st.get("exams") or {}), st.get("exams"))
    check("التاني لسه", "alg" in (st.get("exams") or {}), st.get("exams"))
    check("الملف الفاضي اترحّل", plus.key("fiqh", "الصلاة") in (st.get("plan_assigned") or {}),
          st.get("plan_assigned"))
    check("يومه يوم الامتحان الجاي",
          (st.get("plan_assigned") or {}).get(plus.key("fiqh", "الصلاة"))
          == (d0 + dt.timedelta(days=10)).isoformat(), st.get("plan_assigned"))
    check("الملف الخلص مش اترحّل",
          plus.key("fiqh", "الوضوء") not in (st.get("plan_assigned") or {}),
          st.get("plan_assigned"))
    check("التقرير بيقول الاترحّل", "رحّلت" in res, res[:200])

    st = plus.load()
    st["minutes_by_day"] = {(d0 - dt.timedelta(days=1)).isoformat(): 45,
                            (d0 - dt.timedelta(days=2)).isoformat(): 30}
    st["files_week_goal"] = 3
    plus.save(st)
    d = plus.week_close(plus.load())
    check("عدّ الملفات", d["done"] == 1, d)
    check("جمع الدقايق", d["mins"] == 75, d)
    check("هدف جديد على الوتيرة", d["new_goal"] == 1, d)
    txt = plus.week_close_text(plus.load())
    check("النص فيه الملخص", "قفل الأسبوع" in txt and "ملفات خلصتها" in txt, txt[:200])
    st = plus.load()
    check("الهدف اتخزن", int(st.get("files_week_goal") or 0) == 1, st.get("files_week_goal"))

    res = plus.handle_command("/weekclose")
    check("الأمر شغال", bool(res and res[0]), (res[0][:60] if res else ""))
    res2 = plus.handle_command("/examafter fiqh")
    check("أمر الرحيل شغال", bool(res2 and res2[0]), (res2[0][:60] if res2 else ""))

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات ما بعد الامتحان وقفل الأسبوع ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
