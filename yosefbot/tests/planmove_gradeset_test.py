#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: تحديد يوم ملف في الخطة /planmove + تصحيح درجة /gradeset (البوت الخاص).

    python yosefbot/tests/planmove_gradeset_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-pg-")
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
    today = plus.now_local().date()
    iso = lambda i: (today + __import__("datetime").timedelta(days=i)).isoformat()  # noqa: E731

    # ---------- تحقق من المدخلات
    ok, msg = plus.plan_move("fiqh", iso(2), st=plus.load())
    check("صيغة غلط", ok is False and "/planmove" in msg, msg)
    ok, msg = plus.plan_move("xyz::الوضوء", iso(2), st=plus.load())
    check("مادة مش موجودة", ok is False and "مش موجودة" in msg, msg)
    ok, msg = plus.plan_move("fiqh::حاجة", iso(2), st=plus.load())
    check("ملف مش موجود", ok is False and "مفيش ملف" in msg, msg)
    ok, msg = plus.plan_move("fiqh::الوضوء", "32/13/2026", st=plus.load())
    check("تاريخ غلط", ok is False and "2026" in msg, msg)

    # ---------- تحديد اليوم
    ok, msg = plus.plan_move("fiqh::الوضوء", iso(3), st=plus.load())
    st = plus.load()
    check("اتحدد في الخطة", ok is True, msg)
    check("اليوم محفوظ", st["plan_assigned"].get(plus.key("fiqh", "الوضوء")) == iso(3),
          st["plan_assigned"])
    check("الرسالة فيها فاضل", "فاضل" in msg, msg)

    ok, msg = plus.plan_move("fiqh::الوضوء", iso(0), st=plus.load())
    check("تغيير اليوم", ok is True and "النهارده" in msg, msg)
    st = plus.load()
    check("اليوم اتغيّر", st["plan_assigned"].get(plus.key("fiqh", "الوضوء")) == iso(0),
          st["plan_assigned"])

    rows = plus.plan_left(st)
    check("الملف ظاهر في المتأخر/الخطة", any(r["title"] == "الوضوء" for r in rows), rows)

    ok, msg = plus.plan_move("fiqh::الوضوء", "clear", st=plus.load())
    st = plus.load()
    check("اتشال من الخطة", ok is True and plus.key("fiqh", "الوضوء") not in st["plan_assigned"],
          msg)
    ok, msg = plus.plan_move("fiqh::الوضوء", "clear", st=plus.load())
    check("شيل ملف مش في الخطة", ok is False and "مش في الخطة" in msg, msg)

    plus.mark("fiqh", "الصلاة")
    ok, msg = plus.plan_move("fiqh::الصلاة", iso(1), st=plus.load())
    check("ملف خلص مايتخططش", ok is False and "خلص" in msg, msg)

    # ---------- تصحيح درجة
    plus.add_grade("fiqh", "18/20", name="اختبار", st=plus.load())
    plus.add_grade("fiqh", "15/20", st=plus.load())
    plus.add_grade("alg", "9/10", st=plus.load())

    ok, msg = plus.edit_grade("xyz", "1", "10/20", st=plus.load())
    check("مادة مش موجودة في التصحيح", ok is False and "مش موجودة" in msg, msg)
    ok, msg = plus.edit_grade("fiqh", "9", "10/20", st=plus.load())
    check("رقم غلط", ok is False and "مفيش درجة رقم 9" in msg, msg)
    ok, msg = plus.edit_grade("fiqh", "1", "abc", st=plus.load())
    check("درجة مش بصيغة", ok is False and "gradeset" in msg, msg)
    ok, msg = plus.edit_grade("fiqh", "1", "25/20", st=plus.load())
    check("درجة أكبر من المجموع", ok is False and "المجموع" in msg, msg)

    ok, msg = plus.edit_grade("fiqh", "1", "17/20", st=plus.load())
    st = plus.load()
    rows = st["grades"]["fiqh"]
    check("التصحيح نجح", ok is True, msg)
    check("الدرجة اتصلحت", float(rows[0]["s"]) == 17.0, rows[0])
    check("الاسم فضل زي ما هو", rows[0]["t"] == "اختبار", rows[0])
    check("الرسالة فيها القديم والجديد", "18/20" in msg and "17/20" in msg, msg)
    check("عدد الدرجات ما اتغيرش", len(rows) == 2, rows)
    check("التانية ما اتلمستش", float(rows[1]["s"]) == 15.0, rows[1])

    ok, msg = plus.edit_grade("fiqh", "2", "15/20*40", st=plus.load())
    st = plus.load()
    check("الوزن بيتحدد", ok is True and float(st["grades"]["fiqh"][1].get("w") or 0) == 40.0,
          st["grades"]["fiqh"][1])

    # ---------- الأوامر موصولة
    res = plus.handle_command("/planmove fiqh::الوضوء " + iso(2))
    check("أمر /planmove شغال", bool(res) and bool(res[0]), (res or [""])[0][:80])
    res = plus.handle_command("/planmove")
    check("أمر /planmove من غير وسائط", bool(res) and "/planmove" in res[0],
          (res or [""])[0][:120])
    res = plus.handle_command("/gradeset fiqh 1 19/20")
    check("أمر /gradeset شغال", bool(res) and bool(res[0]), (res or [""])[0][:80])
    res = plus.handle_command("/gradeset")
    check("أمر /gradeset من غير وسائط", bool(res) and "/gradeset" in res[0],
          (res or [""])[0][:120])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات تحديد يوم الملف وتصحيح الدرجة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
