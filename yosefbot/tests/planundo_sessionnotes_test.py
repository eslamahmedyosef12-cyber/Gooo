#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: ارجّع خطتك /planundo + ملاحظات الجلسات /sessionnotes (البوت الخاص).

    python yosefbot/tests/planundo_sessionnotes_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-pu-")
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

    # ---------- مفيش تغيير
    ok, msg = plus.plan_undo()
    check("مفيش تغيير", ok is False and "مفيش تغيير" in msg, msg)

    # ---------- تغييرين: لازم يرجع اللي قبل الأخير
    st = plus.load()
    st["plan_assigned"] = {"fiqh::الوضوء": d1}
    plus.save(st)
    st = plus.load()
    check("مفيش undo لسه", not (st.get("plan_undo") or {}), st.get("plan_undo"))

    st = plus.load()
    st["plan_assigned"] = {"fiqh::الوضوء": d1, "nahw::المرفوعات": d2}
    plus.save(st)
    st = plus.load()
    check("اتسجلت النسخة", (st.get("plan_undo") or {}) == {"fiqh::الوضوء": d1}, st.get("plan_undo"))

    ok, msg = plus.plan_undo()
    check("رجعت", ok is True and "رجّعت" in msg, msg)
    st = plus.load()
    check("الخطة القديمة", st["plan_assigned"] == {"fiqh::الوضوء": d1}, st["plan_assigned"])
    check("اتفضت النسخة", not (st.get("plan_undo") or {}), st.get("plan_undo"))

    ok, msg = plus.plan_undo()
    check("مفيش تاني", ok is False and "مفيش تغيير" in msg, msg)

    # التغيير بعد الرجوع بيسجل من جديد
    st = plus.load()
    st["plan_assigned"] = {}
    plus.save(st)
    ok, msg = plus.plan_undo()
    check("تفريغ الخطة بيترجع", ok is True, msg)
    st = plus.load()
    check("رجعت الملف", st["plan_assigned"] == {"fiqh::الوضوء": d1}, st["plan_assigned"])

    # ---------- ملاحظات الجلسات
    check("مفيش ملاحظات", "مفيش ملاحظات" in plus.session_notes_text(), plus.session_notes_text()[:120])

    plus.log_minutes(25)
    plus.session_note("خلصت أول ٣ صفحات")
    plus.log_minutes(40)
    plus.session_note("راجعت الغلطات")
    txt = plus.session_notes_text()
    check("عنوان", "ملاحظات جلساتك" in txt, txt[:150])
    check("العدد", "2</b> ملاحظة" in txt, txt[:200])
    check("فيه الجديدة", "راجعت الغلطات" in txt, txt[:400])
    check("فيه القديمة", "خلصت أول ٣ صفحات" in txt, txt[:400])
    check("فيه الدقايق", "40 دقيقة" in txt, txt[:400])

    # الحد
    for i in range(8):
        plus.log_minutes(5)
        plus.session_note("ملاحظة %d" % i)
    txt = plus.session_notes_text()
    check("بيحد العدد", txt.count("•") == 6, txt.count("•"))

    # ---------- من الأوامر
    out = plus.handle_command("/planundo")
    check("أمر planundo", out and ("رجّعت" in out[0] or "مفيش تغيير" in out[0]),
          (out or [None])[0])
    out = plus.handle_command("/sessionnotes")
    check("أمر sessionnotes", out and "ملاحظات جلساتك" in out[0], (out or [None])[0])
    out = plus.handle_command("/ملاحظات_جلساتي")
    check("العربي ملاحظات_جلساتي", out and "ملاحظات جلساتك" in out[0], (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه planundo", "/planundo" in h, "")
    check("الدليل فيه sessionnotes", "/sessionnotes" in h, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات ارجّع-خطتك وملاحظات-الجلسات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
