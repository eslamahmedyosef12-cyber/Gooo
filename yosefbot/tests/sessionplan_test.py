#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /sessionplan (جلسة النهارده) + /planorder (ترتيب الملفات) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-sp-")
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
        {"k": "nahw", "n": "النحو", "items": [{"t": "المرفوعات"}, {"t": "المنصوبات"}]},
    ])
    t = plus.now_local().date()

    # ---------- ١) مفيش خطة
    p = plus.session_plan(plus.load())
    check("١ فاضي", p["left"] == 0, p)
    check("١ نص", "مفيش ملفات فاضلة" in plus.session_plan_text(plus.load()), plus.session_plan_text(plus.load()))
    check("١ ترتيب فاضي", plus.plan_order_rows(plus.load()) == [], plus.plan_order_rows(plus.load()))
    check("١ نص ترتيب", "مفيش ملفات فاضلة" in plus.plan_order_text(plus.load()), plus.plan_order_text(plus.load()))

    # ---------- ٢) خطة النهارده
    st = plus.load()
    st.setdefault("plan_assigned", {})
    st["plan_assigned"][plus.key("fiqh", "الوضوء")] = t.isoformat()
    st["plan_assigned"][plus.key("nahw", "المرفوعات")] = t.isoformat()
    st["plan_assigned"][plus.key("fiqh", "الصلاة")] = (t - dt.timedelta(days=1)).isoformat()
    plus.save(st)
    p = plus.session_plan(plus.load())
    check("٢ ملفين", p["left"] == 2, p)
    check("٢ جلسة افتراضية", p["session"] == 25, p)
    check("٢ الإجمالي", p["total"] == 50, p)
    txt = plus.session_plan_text(plus.load())
    check("٢ نص الجلسة", "25</b> دقيقة" in txt, txt)
    check("٢ نص الأمر", "/focus 25" in txt, txt)

    # ---------- ٣) على متوسط الجلسات
    st = plus.load()
    st["sessions_log"] = [{"ts": "2027-01-01T10:00:00", "min": 30},
                          {"ts": "2027-01-01T11:00:00", "min": 30}]
    plus.save(st)
    p = plus.session_plan(plus.load())
    check("٣ الجلسة من المتوسط", p["session"] == 30, p)
    check("٣ الإجمالي", p["total"] == 60, p)
    txt = plus.session_plan_text(plus.load())
    check("٣ نص الساعة", "ساعة" in txt, txt)

    # ---------- ٤) ترتيب الملفات: الأقرب امتحانًا الأول
    plus.set_exam("nahw", (t + dt.timedelta(days=1)).isoformat())
    rows = plus.plan_order_rows(plus.load())
    check("٤ صفين", len(rows) == 2, rows)
    check("٤ النحو الأول", rows and rows[0]["sid"] == "nahw", rows)
    check("٤ الأيام", rows and rows[0]["days"] == 1, rows)
    txt = plus.plan_order_text(plus.load())
    check("٤ نص بكرة", "امتحانها بكرة" in txt, txt)

    # ---------- ٥) الملف اللي خلص مش بيظهر
    st = plus.load()
    st.setdefault("items", {}).setdefault(plus.key("nahw", "المرفوعات"), {})["done"] = t.isoformat()
    plus.save(st)
    rows = plus.plan_order_rows(plus.load())
    check("٥ صف واحد", len(rows) == 1 and rows[0]["sid"] == "fiqh", rows)
    txt = plus.plan_order_text(plus.load())
    check("٥ نص من غير امتحان", "من غير امتحان" in txt, txt)

    # ---------- ٦) الأوامر متسجلة
    for cmd in ("/sessionplan", "/planorder"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, res is not None and isinstance(res[0], str) and res[0], res)
    res = plus.handle_command("/help")
    h = res[0] if res else ""
    for cmd in ("/sessionplan", "/planorder"):
        check("الدليل فيه %s" % cmd, cmd in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
