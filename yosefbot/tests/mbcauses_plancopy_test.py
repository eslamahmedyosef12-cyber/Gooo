#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: أسباب غلطاتك /mbcauses + انسخ خطة يوم /plancopy (البوت الخاص).

    python yosefbot/tests/mbcauses_plancopy_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-mc-")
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

    # ---------- أسباب الغلطات
    total, rows = plus.mb_causes()
    check("مفيش غلطات", total == 0 and rows == [], (total, rows))
    txt = plus.mb_causes_text()
    check("رسالة فاضية", "مفيش غلطات مفتوحة" in txt, txt[:150])

    plus.add_mistake_item("fiqh", "نسيت الخطوات", "نسيان", st=plus.load())
    st = plus.load()
    st.setdefault("mistake_bank", []).append(
        {"d": today.isoformat(), "sid": "nahw", "what": "الفاعل", "why": "", "fixed": ""})
    plus.save(st)

    total, rows = plus.mb_causes()
    check("٢ مفتوحين", total == 2, (total, rows))
    names = dict(rows)
    check("سبب مسجل", names.get("نسيان") == 1, rows)
    check("من غير سبب", names.get("من غير سبب") == 1, rows)

    txt = plus.mb_causes_text()
    check("عنوان", "غلطاتك حسب السبب" in txt, txt[:150])
    check("فيه العدد", "مفتوح: <b>2</b>" in txt, txt[:200])
    check("فيه النسبة", "%" in txt, txt[:400])

    # كلهم بسبب واحد
    st = plus.load()
    for it in st.get("mistake_bank") or []:
        it["why"] = "نسيان"
    plus.save(st)
    total, rows = plus.mb_causes()
    check("سبب واحد بس", total == 2 and len(rows) == 1 and rows[0][1] == 2, rows)
    txt = plus.mb_causes_text()
    check("أكتر سبب", "أكتر سبب" in txt and "نسيان" in txt, txt[:400])

    # المقفول مش بيتحسب
    st = plus.load()
    st["mistake_bank"][0]["fixed"] = today.isoformat()
    plus.save(st)
    total, rows = plus.mb_causes()
    check("المقفول مستبعد", total == 1, (total, rows))

    # ---------- نسخ خطة يوم
    st = plus.load()
    st["plan_assigned"] = {
        "fiqh::الوضوء": today.isoformat(),
        "fiqh::الصلاة": today.isoformat(),
        "nahw::المرفوعات": (today + dt.timedelta(days=1)).isoformat(),
    }
    plus.save(st)
    plus.mark("fiqh", "الوضوء")   # واحد خلص

    ok, msg = plus.plan_copy_day("today", "today")
    check("نفس اليوم", ok is False and "نفس الحاجة" in msg, msg)
    ok, msg = plus.plan_copy_day("يوم غريب", "tomorrow")
    check("يوم غلط", ok is False and "مش مفهوم" in msg, msg)
    ok, msg = plus.plan_copy_day("today", "xx-xx")
    check("هدف غلط", ok is False and "مش مفهوم" in msg, msg)

    ok, msg = plus.plan_copy_day("today", "tomorrow")
    check("اتنقل", ok is True and "اتنقلت" in msg, msg)
    check("واحد بس", "<b>1</b> ملف" in msg, msg)
    check("الخلاصان اتساب", "خلصان" in msg, msg)

    st = plus.load()
    plan = st.get("plan_assigned") or {}
    check("الملف الفاضل اتنقل", plan.get("fiqh::الصلاة") == (today + dt.timedelta(days=1)).isoformat(),
          plan)
    check("الخلاصان في مكانه", plan.get("fiqh::الوضوء") == today.isoformat(), plan)
    check("التاني مكانه", plan.get("nahw::المرفوعات") == (today + dt.timedelta(days=1)).isoformat(),
          plan)

    ok, msg = plus.plan_copy_day("today", "tomorrow")
    check("مفيش فاضل", ok is False and "مفيش ملفات فاضلة" in msg, msg)

    # ---------- من الأوامر
    out = plus.handle_command("/mbcauses")
    check("أمر mbcauses", out and "غلطاتك حسب السبب" in out[0], (out or [None])[0])
    out = plus.handle_command("/أسباب_غلطاتي")
    check("العربي أسباب", out and "غلطاتك حسب السبب" in out[0], (out or [None])[0])
    out = plus.handle_command("/plancopy today tomorrow")
    check("أمر plancopy", out and ("مفيش ملفات فاضلة" in out[0] or "اتنقلت" in out[0]),
          (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه mbcauses", "/mbcauses" in h, "")
    check("الدليل فيه plancopy", "/plancopy" in h, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات أسباب-الغلطات ونسخ-خطة-يوم ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
