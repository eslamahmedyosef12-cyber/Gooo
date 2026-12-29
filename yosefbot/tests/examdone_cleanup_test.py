#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examdone بينضّف الشنطة ومعلومات الامتحان كمان (البوت الخاص)."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-ed2-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}]},
    ])

    plus.set_exam("fiqh", (dt.date.fromisoformat(plus.today()) + dt.timedelta(days=1)).isoformat())
    plus.set_exam("alg", (dt.date.fromisoformat(plus.today()) + dt.timedelta(days=9)).isoformat())
    plus.set_exam_time("fiqh", "09:00")
    plus.set_exam_place("fiqh", "قاعة 3")
    plus.kit_done(1)

    res = plus.handle_command("/examdone fiqh 18/20")
    check("الأمر شغال", res and "سجلت" in res[0], (res or [""])[0][:200])

    st = plus.load()
    check("الموعد اتشال", "fiqh" not in (st.get("exams") or {}), st.get("exams"))
    check("التاني لسه", "alg" in (st.get("exams") or {}), st.get("exams"))
    check("الشنطة اتصفّرت", not plus.kit_items(st)[0]["done"], plus.kit_items(st)[0])
    check("المعلومات اتشالت", not plus.exam_info(st, "fiqh"), plus.exam_info(st, "fiqh"))
    _results = st.get("exam_results") or {}
    check("النتيجة اتسجلت", bool(_results.get("fiqh")), _results)
    check("فيه سطر التنضيف", "صفّرت شنطة الامتحان" in res[0], res[0][:600])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات تنضيف الامتحان ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
