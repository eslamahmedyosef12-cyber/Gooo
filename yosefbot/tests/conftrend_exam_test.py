#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /conftrend (اتجاه الثقة) و /confexam (ثقة قبل الامتحان)."""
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}]},
    ])

    t = plus.conf_trend_text()
    check("اتجاه فاضي", "مفيش تاريخ تقييمات" in t, t[:200])

    plus.set_subject_conf("fiqh", 2)
    plus.set_subject_conf("alg", 4)
    st = plus.load()
    check("التاريخ اتسجل", len(st.get("conf_hist") or []) == 2, st.get("conf_hist"))

    old = (dt.date.fromisoformat(plus.today()) - dt.timedelta(days=20)).isoformat()
    st["conf_hist"].append({"d": old, "k": "fiqh", "s": 5})
    plus.save(st)

    t = plus.conf_trend_text()
    check("فيه الأسبوع ده", "الأسبوع ده" in t, t[:400])
    check("فيه النزول", "↓" in t, t[:400])
    check("فيه المادة الضعيفة", "الفقه" in t, t[:400])

    t = plus.conf_exam_text()
    check("مفيش امتحانات", "مفيش امتحانات جاية" in t, t[:200])

    ok = plus.set_exam("fiqh", (dt.date.fromisoformat(plus.today()) + dt.timedelta(days=3)).isoformat())
    check("اتسجل امتحان", bool(ok), ok)
    t = plus.conf_exam_text()
    check("فيه المادة", "الفقه" in t, t[:400])
    check("فيه بعد 3 يوم", "بعد 3 يوم" in t, t[:400])
    check("فيه اقتراح سبرنت", "/sprint fiqh" in t, t[:500])

    res = plus.handle_command("/conftrend")
    check("الأمر شغال", res and "اتجاه ثقتك" in res[0], (res or [""])[0][:200])
    res = plus.handle_command("/confexam")
    check("أمر الامتحان شغال", res and "ثقتك قبل امتحاناتك" in res[0], (res or [""])[0][:200])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات اتجاه الثقة وامتحاناتها ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
