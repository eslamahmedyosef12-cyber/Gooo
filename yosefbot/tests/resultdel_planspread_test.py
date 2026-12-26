#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: حذف نتيجة امتحان /resultdel + توزيع ملفات مادة على أيام /planspread (البوت الخاص).

    python yosefbot/tests/resultdel_planspread_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-rp-")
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
    today = plus.now_local().date()

    # ---------- حذف نتيجة
    ok, msg = plus.del_exam_result("xyz", "1", st=plus.load())
    check("مادة مش موجودة", ok is False and "مش موجودة" in msg, msg)
    ok, msg = plus.del_exam_result("fiqh", "1", st=plus.load())
    check("مفيش نتايج", ok is False and "مفيش نتيجة" in msg, msg)

    plus.add_exam_result("fiqh", "18", "20", st=plus.load())
    plus.add_exam_result("fiqh", "15", "20", st=plus.load())
    plus.add_exam_result("alg", "9", "10", st=plus.load())
    st = plus.load()
    check("٣ نتايج", len(st["exam_results"]["fiqh"]) == 2 and len(st["exam_results"]["alg"]) == 1,
          st["exam_results"])

    ok, msg = plus.del_exam_result("fiqh", "9", st=plus.load())
    check("رقم غلط", ok is False and "مفيش نتيجة رقم 9" in msg, msg)
    ok, msg = plus.del_exam_result("fiqh", "abc", st=plus.load())
    check("رقم مش رقم", ok is False, msg)

    rows = plus.result_rows_numbered("fiqh", st=st)
    check("الترقيم ١،٢", [r["n"] for r in rows] == [1, 2], rows)

    ok, msg = plus.del_exam_result("fiqh", "2", st=plus.load())
    st = plus.load()
    check("اتشالت التانية", ok is True and len(st["exam_results"]["fiqh"]) == 1, msg)
    check("الـ15 هي اللي اتشالت", float(st["exam_results"]["fiqh"][0]["s"]) == 18.0,
          st["exam_results"]["fiqh"])
    check("الرسالة فيها 75%", "75%" in msg, msg)
    check("الجبر متأثرش", len(st["exam_results"]["alg"]) == 1, st["exam_results"]["alg"])

    # ---------- توزيع الملفات
    ok, msg = plus.plan_spread("xyz", "3", st=plus.load())
    check("مادة مش موجودة", ok is False and "مش موجودة" in msg, msg)
    ok, msg = plus.plan_spread("fiqh", "abc", st=plus.load())
    check("أيام مش رقم", ok is False, msg)
    ok, msg = plus.plan_spread("fiqh", "0", st=plus.load())
    check("صفر أيام مرفوض", ok is False and "من ١" in msg, msg)
    ok, msg = plus.plan_spread("alg", "3", st=plus.load())
    check("توزيع ملف واحد", ok is True, msg)

    ok, msg = plus.plan_spread("fiqh", "3", st=plus.load())
    st = plus.load()
    check("توزيع ٣ ملفات", ok is True, msg)
    check("الرسالة فيها العدد", "3" in msg, msg)
    days = [st["plan_assigned"].get(plus.key("fiqh", t)) for t in ("الوضوء", "الصلاة", "الزكاة")]
    check("كل ملف له يوم", all(days), days)
    check("٣ أيام مختلفة", len(set(days)) == 3, days)
    check("يبدأ من النهارده", days[0] == today.isoformat(), days)

    # ملف خلص مايتوزعش
    plus.mark("fiqh", "الوضوء")
    ok, msg = plus.plan_spread("fiqh", "2", st=plus.load())
    st = plus.load()
    check("التوزيع بيتخطى اللي خلص", ok is True and
          plus.key("fiqh", "الوضوء") in st["plan_assigned"], msg)

    # بيتخطى يوم امتحان
    plus.set_exam("alg", (today + dt.timedelta(days=1)).isoformat())
    st = plus.load()
    st["items"].pop(plus.key("fiqh", "الزكاة"), None)
    plus.save(st)
    ok, msg = plus.plan_spread("fiqh", "2", st=plus.load())
    st = plus.load()
    day = st["plan_assigned"].get(plus.key("fiqh", "الصلاة"))
    check("بيتخطى يوم الامتحان", ok is True and day != (today + dt.timedelta(days=1)).isoformat(),
          (day, msg))

    # كل الأيام امتحانات
    st = plus.load()
    st["exams"] = {}
    for i in range(0, 16):
        st["exams"]["x%d" % i] = (today + dt.timedelta(days=i)).isoformat()
    plus.save(st)
    ok, msg = plus.plan_spread("fiqh", "4", st=plus.load())
    check("مفيش أيام فاضية", ok is False and "امتحانات" in msg, msg)

    # ---------- الأوامر موصولة
    st = plus.load()
    st["exams"] = {}
    plus.save(st)
    res = plus.handle_command("/resultdel fiqh 1")
    check("أمر /resultdel شغال", bool(res) and bool(res[0]), (res or [""])[0][:80])
    res = plus.handle_command("/resultdel")
    check("أمر /resultdel من غير وسائط", bool(res) and "/resultdel" in res[0],
          (res or [""])[0][:120])
    res = plus.handle_command("/planspread fiqh 2")
    check("أمر /planspread شغال", bool(res) and bool(res[0]), (res or [""])[0][:80])
    res = plus.handle_command("/planspread")
    check("أمر /planspread من غير وسائط", bool(res) and "/planspread" in res[0],
          (res or [""])[0][:120])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات حذف النتيجة وتوزيع الملفات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
