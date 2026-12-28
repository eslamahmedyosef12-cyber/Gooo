#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: إلغاء ملاحظة مستنية /cancel (البوت الخاص).

    python yosefbot/tests/cancel_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-cn-")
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
    ])

    # مفيش حاجة مستنية
    out = plus.handle_command("/cancel")
    check("مفيش حاجة", out and "مفيش حاجة مستنية" in out[0], (out or [None])[0])

    # نحضّر ملاحظة مستنية
    text = plus.ask_note("fiqh", 0)
    check("سأل على الملاحظة", "اكتب الملاحظة" in text, text[:200])
    check("فيه التلميح للإلغاء", "/cancel" in text, text[:300])
    pend = plus.pending_note()
    check("الملاحظة مستنية", pend is not None and pend.get("sid") == "fiqh", pend)

    out = plus.handle_command("/cancel")
    check("اتلغت", out and "اتلغت" in out[0], (out or [None])[0])
    check("مفيش مستني", plus.pending_note() is None, plus.pending_note())

    # العربي
    plus.ask_note("fiqh", 1)
    check("مستنية تاني", plus.pending_note() is not None, plus.pending_note())
    out = plus.handle_command("/إلغاء")
    check("العربي إلغاء", out and "اتلغت" in out[0], (out or [None])[0])
    check("اتلغت تاني", plus.pending_note() is None, plus.pending_note())

    # الملاحظة مش بتتسجل بعد الإلغاء
    check("مفيش ملاحظة", plus.get_note("fiqh", "الوضوء") == "", plus.get_note("fiqh", "الوضوء"))

    h = plus.help_text()
    check("الدليل فيه cancel", "/cancel" in h, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات إلغاء-الملاحظة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
