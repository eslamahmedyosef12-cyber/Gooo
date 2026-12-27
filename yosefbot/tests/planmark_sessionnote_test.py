#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: خلّصت ملف من الخطة /planmark + ملاحظة جلسة /sessionnote (البوت الخاص).

    python yosefbot/tests/planmark_sessionnote_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-pm-")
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
        {"k": "nahw", "n": "النحو", "items": [{"t": "المرفوعات"}]},
    ])
    today = plus.now_local().date()

    # ---------- خلّصت ملف
    ok, msg = plus.plan_mark("nope", 1)
    check("مادة غلط", ok is False and "مش موجودة" in msg, msg)
    ok, msg = plus.plan_mark("fiqh", 1)
    check("مفيش خطة", ok is False and "مفيش ملفات" in msg, msg)

    st = plus.load()
    st["plan_assigned"] = {
        "fiqh::الوضوء": today.isoformat(),
        "fiqh::الصلاة": today.isoformat(),
        "nahw::المرفوعات": today.isoformat(),
        "fiqh::الزكاة": (today + dt.timedelta(days=1)).isoformat(),
    }
    plus.save(st)

    ok, msg = plus.plan_mark("fiqh", 9)
    check("رقم كبير", ok is False and "2</b> ملف بس" in msg, msg)
    ok, msg = plus.plan_mark("fiqh", "x")
    check("رقم غلط", ok is False and "رقم الملف" in msg, msg)

    ok, msg = plus.plan_mark("fiqh", 1)
    check("اتعلم خلصان", ok is True and "خلّصت" in msg, msg)
    st = plus.load()
    done = [k for k, v in (st.get("items") or {}).items() if v.get("done")]
    check("واحد خلص", len(done) == 1, done)
    check("من النهارده بس", all(k.startswith("fiqh::") for k in done), done)
    check("فاضل واحد", "فاضل <b>1</b>" in msg, msg)

    ok, msg = plus.plan_mark("fiqh", 1)
    check("التاني", ok is True, msg)
    check("خلصت المادة", "خلصت خطة النهارده" in msg, msg)

    ok, msg = plus.plan_mark("fiqh", 1)
    check("مفيش فاضل", ok is False and "مفيش ملفات" in msg, msg)

    # ملف بكرة مش بيتلمس
    st = plus.load()
    check("بكرة لسه", not (st["items"].get("fiqh::الزكاة") or {}).get("done"), st["items"].get("fiqh::الزكاة"))

    # ---------- ملاحظة جلسة
    ok, msg = plus.session_note("خلصت أول ٣ صفحات")
    check("مفيش جلسة", ok is False and "مفيش جلسة" in msg, msg)

    plus.log_minutes(25)
    ok, msg = plus.session_note("   ")
    check("نص فاضي", ok is False and "اكتب الملاحظة" in msg, msg)
    ok, msg = plus.session_note("  خلصت أول ٣ صفحات  ")
    check("اتكتبت", ok is True and "اتكتبت" in msg, msg)
    check("فيها الدقايق", "25" in msg, msg)

    st = plus.load()
    log = st.get("sessions_log") or []
    check("على آخر جلسة", log and log[-1].get("n") == "خلصت أول ٣ صفحات", log[-1] if log else None)
    check("الدقايق متغيرتش", int(log[-1].get("min") or 0) == 25, log[-1])

    # جلسة تانية مش بتاخد الملاحظة القديمة
    plus.log_minutes(10)
    st = plus.load()
    log = st.get("sessions_log") or []
    check("الجديدة من غير ملاحظة", "n" not in log[-1], log[-1])
    check("القديمة فيها", log[-2].get("n") == "خلصت أول ٣ صفحات", log[-2])

    # ---------- من الأوامر
    out = plus.handle_command("/planmark nahw 1")
    check("أمر planmark", out and "خلّصت" in out[0], (out or [None])[0])
    out = plus.handle_command("/خلّصت_ملف fiqh 1")
    check("العربي خلصت_ملف", out and ("مفيش ملفات" in out[0] or "خلّصت" in out[0]),
          (out or [None])[0])
    out = plus.handle_command("/sessionnote راجعت الغلطات")
    check("أمر sessionnote", out and "اتكتبت" in out[0], (out or [None])[0])
    out = plus.handle_command("/ملاحظة_جلسة نص تاني")
    check("العربي ملاحظة_جلسة", out and "اتكتبت" in out[0], (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه planmark", "/planmark" in h, "")
    check("الدليل فيه sessionnote", "/sessionnote" in h, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات خلّصت-ملف وملاحظة-جلسة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
