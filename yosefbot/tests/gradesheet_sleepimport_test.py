#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /gradesheet (ورقة الدرجات) + /sleepimport (نوم دفعة) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-gsi-")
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
    t = plus.now_local().date()

    # ---------- ١) مفيش درجات
    txt = plus.grade_sheet_txt(plus.load())
    check("الورقة فيها العنوان", "ورقة درجاتي" in txt, txt[:200])
    check("بتقول مفيش درجات", "مفيش درجات" in txt, txt[:300])

    # ---------- ٢) درجات في مادتين
    st = plus.load()
    st["grades"] = {
        "fiqh": [{"s": 18, "m": 20, "w": 1, "t": "اختبار", "d": t.isoformat()},
                 {"s": 15, "m": 20, "w": 1, "t": "واجب", "d": (t - dt.timedelta(days=2)).isoformat()}],
        "alg": [{"s": 25, "m": 30, "w": 1, "t": "امتحان", "d": t.isoformat()}],
    }
    plus.save(st)
    txt = plus.grade_sheet_txt(plus.load())
    check("فيه الفقه", "الفقه" in txt, txt[:400])
    check("فيه الجبر", "الجبر" in txt, txt[:600])
    check("عدد الدرجات", "2 درجة" in txt, txt[:400])
    check("المتوسط محسوب", "المتوسط" in txt, txt[:400])
    check("درجة ١٨ من ٢٠", "18/20" in txt, txt[:600])
    check("النسبة ٩٠٪", "90%" in txt, txt[:600])
    check("اسم الاختبار", "اختبار" in txt, txt[:600])

    # ---------- ٣) نوم دفعة واحدة
    ok, msg = plus.sleep_import("", plus.load())
    check("نص فاضي مرفوض", ok is False, msg)
    ok, msg = plus.sleep_import("من غير نقطتين", plus.load())
    check("سطر غلط مرفوض", ok is False, msg)
    check("الرسالة فيها الشكل", "2026-12-28:7" in msg, msg)

    d1 = (t - dt.timedelta(days=1)).isoformat()
    d2 = (t - dt.timedelta(days=2)).isoformat()
    ok, msg = plus.sleep_import("%s:7 | %s:6.5" % (d1, d2), plus.load())
    check("النوم اتسجل", ok is True, msg)
    check("الرسالة فيها ٢", "<b>2</b>" in msg, msg)
    st = plus.load()
    check("اليومين في الحالة", len(st["sleep"]) == 2, st["sleep"])
    check("ساعات اليوم الأول", float(st["sleep"][d1]) == 7.0, st["sleep"])
    check("ساعات اليوم التاني", float(st["sleep"][d2]) == 6.5, st["sleep"])

    future = (t + dt.timedelta(days=2)).isoformat()
    ok, msg = plus.sleep_import("%s:8 | %s:9" % (d1, future), plus.load())
    check("المستقبل بيتخطى", ok is True and "<b>1</b>" in msg, msg)
    check("اليوم المستقبلي مش متسجل", future not in plus.load()["sleep"], plus.load()["sleep"])
    check("اليوم القديم اتحدّث", float(plus.load()["sleep"][d1]) == 8.0, plus.load()["sleep"])

    ok, msg = plus.sleep_import("%s:0" % d1, plus.load())
    check("صفر ساعة مرفوض", ok is False, msg)
    ok, msg = plus.sleep_import("%s:20" % d1, plus.load())
    check("٢٠ ساعة مرفوض", ok is False, msg)

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
