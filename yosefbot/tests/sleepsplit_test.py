#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /sleepsplit + /mbfresh في البوت الخاص."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-ss-")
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


def day_of(weekday, back=0):
    d = plus.now_local().date() - dt.timedelta(days=back)
    while d.weekday() != weekday:
        d -= dt.timedelta(days=1)
    return d


def main():
    plus.update_sections([{"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}]}])
    t = plus.now_local().date()

    # ---------- 1) نوم المدرسة مقابل الويكند
    txt = plus.sleep_split_text(plus.load())
    check("من غير نوم بيقول", "/sleep 7.5" in txt, txt[:200])

    st = plus.load()
    st["sleep"] = {
        day_of(1).isoformat(): 6.0,      # ثلاثاء (مدرسة)
        day_of(2).isoformat(): 6.5,      # أربعاء (مدرسة)
        day_of(4).isoformat(): 9.0,      # جمعة (ويكند)
        day_of(5).isoformat(): 9.5,      # سبت (ويكند)
    }
    plus.save(st)

    d = plus.sleep_split_rows(plus.load())
    check("٢ مدرسة", len(d["school"]) == 2, d)
    check("٢ ويكند", len(d["weekend"]) == 2, d)
    txt = plus.sleep_split_text(plus.load())
    check("النص فيه المدرسة", "أيام المدرسة" in txt, txt[:400])
    check("النص فيه الويكند", "الويكند" in txt, txt[:400])
    check("بيحذر من التعويض", "بتعوّض" in txt, txt[:600])

    # ---------- 2) أخطاء بنك الغلطات الجديدة
    txt = plus.mb_fresh_text(plus.load())
    check("من غير أخطاء بيقول", "/mb" in txt, txt[:200])

    st = plus.load()
    st["mistake_bank"] = [
        {"d": t.isoformat(), "sid": "fiqh", "what": "غلطة ١"},
        {"d": (t - dt.timedelta(days=2)).isoformat(), "sid": "fiqh", "what": "غلطة ٢"},
        {"d": (t - dt.timedelta(days=10)).isoformat(), "sid": "alg", "what": "غلطة ٣"},
    ]
    plus.save(st)

    d = plus.mb_fresh(plus.load())
    check("٢ جديدة", d["new"] == 2, d)
    check("١ قديمة", d["old"] == 1, d)
    check("الفقه في التوزيع", d["by_sid"].get("fiqh") == 2, d["by_sid"])
    txt = plus.mb_fresh_text(plus.load())
    check("النص فيه زادت", "زادت" in txt, txt[:400])
    check("النص فيه الفقه", "الفقه" in txt, txt[:500])

    res = plus.handle_command("/sleepsplit")
    check("أمر النوم شغال", bool(res and res[0]), res)
    res2 = plus.handle_command("/mbfresh")
    check("أمر الأخطاء شغال", bool(res2 and res2[0]), res2)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات نوم المدرسة/الويكند والأخطاء الجديدة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
