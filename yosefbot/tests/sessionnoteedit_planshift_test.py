#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: عدّل ملاحظة آخر جلسة /sessionnoteedit + زحزح خطتك /planshift (الخاص).

    python yosefbot/tests/sessionnoteedit_planshift_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-se-")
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
    d1 = today.isoformat()
    d2 = (today + dt.timedelta(days=1)).isoformat()

    # ---------- تعديل ملاحظة جلسة
    ok, msg = plus.session_note_edit("نص")
    check("مفيش جلسة", ok is False and "مفيش جلسة" in msg, msg)

    plus.log_minutes(25)
    ok, msg = plus.session_note_edit("نص")
    check("مفيش ملاحظة", ok is False and "مفيهاش ملاحظة" in msg, msg)

    plus.session_note("خلصت أول ٣ صفحات")
    ok, msg = plus.session_note_edit("")
    check("بيعرض الحالية", ok is not True and "خلصت أول ٣ صفحات" in msg, msg)

    ok, msg = plus.session_note_edit("  خلصت الصفحات كلها  ")
    check("اتعدلت", ok is True and "اتعدلت" in msg, msg)
    st = plus.load()
    check("النص الجديد", (st["sessions_log"][-1].get("n")) == "خلصت الصفحات كلها", st["sessions_log"])

    ok, msg = plus.session_note_edit("-")
    check("اتشالت", ok is True and "اتشالت" in msg, msg)
    st = plus.load()
    check("مفيش ملاحظة", "n" not in st["sessions_log"][-1], st["sessions_log"])

    # ---------- زحزحة الخطة
    ok, msg = plus.plan_shift("1")
    check("خطة فاضية", ok is False and "خطتك فاضية" in msg, msg)
    ok, msg = plus.plan_shift("0")
    check("صفر", ok is False and "صفر" in msg, msg)
    ok, msg = plus.plan_shift("40")
    check("حد أقصى", ok is False and "من -٣٠" in msg, msg)
    ok, msg = plus.plan_shift("x")
    check("مش رقم", ok is False and "عدد الأيام" in msg, msg)

    st = plus.load()
    st["plan_assigned"] = {
        "fiqh::الوضوء": d1,
        "nahw::المرفوعات": d2,
        "fiqh::الصلاة": (today - dt.timedelta(days=1)).isoformat(),
    }
    plus.save(st)
    plus.mark("fiqh", "الوضوء")

    ok, msg = plus.plan_shift("1")
    check("اتزحزحت", ok is True and "<b>1</b> ملف" in msg, msg)
    check("فيه السكيبات", "اتساب" in msg, msg)
    st = plus.load()
    plan = st["plan_assigned"]
    check("بكرة اتنقل", plan.get("nahw::المرفوعات") == (today + dt.timedelta(days=2)).isoformat(),
          plan)
    check("الخلاصان مكانه", plan.get("fiqh::الوضوء") == d1, plan)
    check("اللي عدّى مكانه", plan.get("fiqh::الصلاة") == (today - dt.timedelta(days=1)).isoformat(),
          plan)

    # رجوع للخلف
    ok, msg = plus.plan_shift("-1")
    check("للخلف", ok is True and "قدّم" in msg, msg)
    st = plus.load()
    check("رجع مكانه", st["plan_assigned"].get("nahw::المرفوعات") == d2, st["plan_assigned"])

    # ---------- من الأوامر
    out = plus.handle_command("/sessionnoteedit نص تاني")
    check("أمر sessionnoteedit", out and ("ملاحظة" in out[0]), (out or [None])[0])
    out = plus.handle_command("/planshift 1")
    check("أمر planshift", out and ("ملف" in out[0] or "فاضية" in out[0] or "مفيش" in out[0]),
          (out or [None])[0])
    out = plus.handle_command("/زحزح_خطتي -1")
    check("العربي زحزح", out and ("قدّم" in out[0] or "أخّر" in out[0] or "مفيش" in out[0]),
          (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه sessionnoteedit", "/sessionnoteedit" in h, "")
    check("الدليل فيه planshift", "/planshift" in h, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات تعديل-ملاحظة-الجلسة وزحزحة-الخطة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
