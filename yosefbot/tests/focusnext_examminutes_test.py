#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: جلسة على الملف الجاي /focusnext + دقايق الامتحان /examminutes (البوت الخاص).

    python yosefbot/tests/focusnext_examminutes_test.py
"""
import datetime as dt
import os
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-fn-")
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

    # ---------- focusnext
    ok, msg = plus.focus_next("abc", st=plus.load())
    check("مدة مش رقم", ok is False and "/focusnext" in msg, msg)
    ok, msg = plus.focus_next("1", st=plus.load())
    check("مدة صغيرة مرفوضة", ok is False and "٥" in msg, msg)
    plus.plan_move("fiqh::الوضوء", today.isoformat(), st=plus.load())
    ok, msg = plus.focus_next("25", st=plus.load())
    st = plus.load()
    check("الجلسة بدأت", ok is True, msg)
    check("المدة ٢٥", int(st["focus"]["minutes"]) == 25, st.get("focus"))
    check("فيه ملف متسجل", bool(st["focus"]["title"]), st.get("focus"))
    check("فيه مادة متسجلة", bool(st["focus"]["sid"]), st.get("focus"))
    check("الوقت لسه", int(st["focus"]["ends"]) > int(time.time()), st.get("focus"))

    ok, msg = plus.focus_next("30", st=plus.load())
    check("مش بيبدأ جلسة تانية", ok is False and "جلسة شغالة" in msg, msg)

    st = plus.load()
    st["focus"] = None
    plus.save(st)
    plus.set_exam("alg", (today + dt.timedelta(days=2)).isoformat())
    ok, msg = plus.focus_next("15", st=plus.load())
    st = plus.load()
    check("اختار مادة الامتحان", ok is True and st["focus"]["sid"] == "alg", st.get("focus"))

    # ---------- examminutes
    st = plus.load()
    st["focus"] = None
    plus.save(st)
    rows = plus.exam_minutes(plus.load())
    check("امتحان واحد", len(rows) == 1, rows)
    r = rows[0]
    check("المادة صح", r["sid"] == "alg", r)
    check("فاضل يومين", r["days"] == 2, r)
    check("فاضل ملف واحد", r["left"] == 1, r)
    check("دقايق في اليوم موجبة", r["per_day"] >= 1, r)

    txt = plus.exam_minutes_text(plus.load())
    check("النص فيه المادة", "الجبر" in txt, txt[:400])
    check("النص فيه فاضل", "فاضل" in txt, txt[:400])

    # من غير امتحانات
    st = plus.load()
    st["exams"] = {}
    plus.save(st)
    txt = plus.exam_minutes_text(plus.load())
    check("مفيش امتحانات", "مفيش امتحانات" in txt, txt[:200])

    # ---------- الأوامر موصولة
    res = plus.handle_command("/focusnext 20")
    check("أمر /focusnext شغال", bool(res) and bool(res[0]), (res or [""])[0][:80])
    res = plus.handle_command("/examminutes")
    check("أمر /examminutes شغال", bool(res) and bool(res[0]), (res or [""])[0][:80])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الجلسة على الجاي ودقايق الامتحان ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
