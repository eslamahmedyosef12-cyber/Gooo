#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: خطتك مادة بمادة /planby (البوت الخاص).

    python yosefbot/tests/planby_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-pb-")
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
    d1 = today.isoformat()
    d2 = (today + dt.timedelta(days=1)).isoformat()

    rows = plus.plan_by_subject()
    check("خطة فاضية", rows == [], rows)
    txt = plus.plan_by_subject_text()
    check("رسالة فاضية", "خطتك فاضية" in txt, txt[:150])

    st = plus.load()
    st["plan_assigned"] = {
        "fiqh::الوضوء": d1, "fiqh::الصلاة": d1, "fiqh::الزكاة": d2,
        "nahw::المرفوعات": d2,
    }
    plus.save(st)
    plus.mark("fiqh", "الوضوء")

    rows = plus.plan_by_subject()
    check("مادتين", len(rows) == 2, rows)
    check("الفقه الأول", rows[0]["sid"] == "fiqh", rows[0])
    check("٣ ملفات", rows[0]["total"] == 3, rows[0])
    check("خلص ١", rows[0]["done"] == 1, rows[0])
    check("فاضل ٢", rows[0]["left"] == 2, rows[0])
    check("النحو ١", [r for r in rows if r["sid"] == "nahw"][0]["total"] == 1, rows)

    txt = plus.plan_by_subject_text()
    check("عنوان", "خطتك مادة بمادة" in txt, txt[:150])
    check("فيه الإجمالي", "في الخطة: <b>4</b>" in txt, txt[:200])
    check("فيه النسبة", "خلصت 33%" in txt, txt[:400])
    check("فيه المتأخر", "أكتر حاجة متأخرة" in txt and "الفقه" in txt, txt[:500])

    # كل اللي في الخطة خلص
    for t in ("الصلاة", "الزكاة"):
        plus.mark("fiqh", t)
    plus.mark("nahw", "المرفوعات")
    txt = plus.plan_by_subject_text()
    check("كله خلص", "كل اللي في خطتك خلص" in txt, txt[:400])

    # ---------- من الأوامر
    out = plus.handle_command("/planby")
    check("أمر planby", out and "خطتك مادة بمادة" in out[0], (out or [None])[0])
    out = plus.handle_command("/خطتي_بمادة")
    check("العربي خطتي_بمادة", out and "خطتك مادة بمادة" in out[0], (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه planby", "/planby" in h, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات خطتك-مادة-بمادة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
