#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: خلصت امتحان /examdone + الأيام الفاضية /planfree (البوت الخاص).

    python yosefbot/tests/examdone_planfree_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-ed-")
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
        {"k": "nahw", "n": "النحو", "items": [{"t": "المرفوعات"}]},
    ])
    today = plus.now_local().date()

    # ---------- خلصت امتحان
    ok, msg = plus.exam_done("nope", "18/20")
    check("مادة غلط", ok is False and "مش موجودة" in msg, msg)
    ok, msg = plus.exam_done("fiqh", "18")
    check("درجة من غير /", ok is False and "18/20" in msg, msg)
    ok, msg = plus.exam_done("fiqh", "30/20")
    check("درجة أكبر من", ok is False and "بين" in msg, msg)

    # امتحانين: واحد قريب وواحد بعيد
    near = today + dt.timedelta(days=3)
    far = today + dt.timedelta(days=20)
    st = plus.load()
    st.setdefault("exams", {})["fiqh"] = near.isoformat()
    st["exams"]["nahw"] = far.isoformat()
    plus.save(st)

    ok, msg = plus.exam_done("fiqh", "18/20")
    check("اتسجلت النتيجة", ok is True and "90%" in msg, msg)
    check("اتشال التاريخ", "اتشال تاريخ الامتحان" in msg, msg)
    st = plus.load()
    check("مش في القائمة", "fiqh" not in (st.get("exams") or {}), st.get("exams"))
    check("التاني لسه", (st.get("exams") or {}).get("nahw") == far.isoformat(), st.get("exams"))
    rows = (st.get("exam_results") or {}).get("fiqh") or []
    check("النتيجة متخزنة", len(rows) == 1 and float(rows[0]["s"]) == 18.0
          and float(rows[0]["m"]) == 20.0, rows)
    check("الجاي النحو", "النحو" in msg, msg)

    # امتحان أخير يتشال → رسالة مفيش امتحانات
    ok, msg = plus.exam_done("nahw", "9/10")
    check("آخر امتحان", ok is True and "مفيش امتحانات تانية" in msg, msg)

    # ---------- الأيام الفاضية
    st = plus.load()
    st["plan_assigned"] = {
        "fiqh::الوضوء": today.isoformat(),
        "fiqh::الصلاة": (today + dt.timedelta(days=1)).isoformat(),
    }
    st.setdefault("exams", {})["fiqh"] = (today + dt.timedelta(days=5)).isoformat()
    plus.save(st)

    rows = plus.plan_free_days(14)
    check("١٤ يوم", len(rows) == 14, len(rows))
    check("أول يوم فيه ملف", rows[0]["files"] == 1, rows[0])
    check("تاني يوم فيه ملف", rows[1]["files"] == 1, rows[1])
    check("تالت يوم فاضي", rows[2]["files"] == 0 and not rows[2]["exams"], rows[2])
    check("يوم الامتحان معلّم", rows[5]["exams"] == ["الفقه"], rows[5])
    check("اسم اليوم", rows[0]["wd"] in plus.DAYS_AR, rows[0]["wd"])

    txt = plus.plan_free_text(14)
    check("عنوان", "الأيام الفاضية" in txt, txt[:150])
    check("فيه العدد", "يوم فاضي" in txt, txt[:200])
    check("فيه تحذير الامتحان", "أيام فيها امتحان" in txt and "الفقه" in txt, txt[:500])
    check("فيه التلميح", "/planspread" in txt, txt[:600])

    # خطة مليانة
    st = plus.load()
    st["plan_assigned"] = {"nahw::ملف%d" % i: (today + dt.timedelta(days=i)).isoformat()
                           for i in range(14)}
    plus.save(st)
    txt = plus.plan_free_text(14)
    check("مفيش فاضي", "مفيش أيام فاضية" in txt, txt[:300])

    # ---------- من الأوامر
    out = plus.handle_command("/examdone fiqh 15/20")
    check("أمر examdone", out and "75%" in out[0], (out or [None])[0])
    out = plus.handle_command("/خلصت_امتحان fiqh 16/20")
    check("العربي خلصت", out and "80%" in out[0], (out or [None])[0])
    out = plus.handle_command("/planfree")
    check("أمر planfree", out and "الأيام الفاضية" in out[0], (out or [None])[0])
    out = plus.handle_command("/أيام_فاضية")
    check("العربي فاضية", out and "الأيام الفاضية" in out[0], (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه examdone", "/examdone" in h, "")
    check("الدليل فيه planfree", "/planfree" in h, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات خلصت-امتحان والأيام الفاضية ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
