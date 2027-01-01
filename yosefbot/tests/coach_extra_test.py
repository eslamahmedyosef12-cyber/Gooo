#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: سطر الأولوية في /dayload + سطر الغلطات في /coach — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-ce-")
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
    t = plus.now_local().date()

    # ---------- ١) dayload من غير خطة
    txt = plus.day_load_text(plus.load())
    check("١ مفيش أولوية", "ابدأ بـ" not in txt, txt)

    # ---------- ٢) الأولوية في dayload
    st = plus.load()
    st.setdefault("plan_assigned", {})
    st["plan_assigned"][plus.key("fiqh", "الوضوء")] = t.isoformat()
    st["plan_assigned"][plus.key("nahw", "المرفوعات")] = t.isoformat()
    plus.save(st)
    plus.set_exam("nahw", (t + dt.timedelta(days=1)).isoformat())
    txt = plus.day_load_text(plus.load())
    check("٢ فيه أولوية", "ابدأ بـ<b>النحو</b>" in txt, txt)
    check("٢ الملف", "المرفوعات" in txt, txt)

    # ---------- ٣) coach من غير غلطات
    txt = plus.coach_text(plus.load())
    check("٣ مفيش غلطات", "غلطاتك:" not in txt, txt)

    # ---------- ٤) سطر الغلطات في coach
    st = plus.load()
    bank = st.setdefault("mistake_bank", [])
    bank.append({"sid": "fiqh", "what": "غلطة", "d": t.isoformat(), "note": "", "fixed": ""})
    plus.save(st)
    txt = plus.coach_text(plus.load())
    check("٤ سطر الغلطات", "غلطاتك: <b>1</b> مفتوحة" in txt, txt)

    # ---------- ٥) مع وتيرة
    plus.set_exam("fiqh", (t + dt.timedelta(days=2)).isoformat())
    txt = plus.coach_text(plus.load())
    check("٥ الوتيرة", "في اليوم قبل الامتحان" in txt, txt)

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
