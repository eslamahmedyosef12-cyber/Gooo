#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /confplan (خطة على الثقة والامتحانات) + سطر الثقة في البريف."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-cp-")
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

    t = plus.conf_plan_text()
    check("خطة فاضية", "لسه ما قيّمتش" in t, t[:200])

    plus.set_subject_conf("fiqh", 4)
    plus.set_subject_conf("alg", 4)
    t = plus.conf_plan_text()
    check("مفيش أولوية", "ثقتك كويسة" in t, t[:300])

    plus.set_subject_conf("alg", 1)
    t = plus.conf_plan_text()
    check("الجبر الأول", "<b>1. الجبر</b>" in t, t[:400])
    check("فيه سبب", "ثقة 1/5" in t, t[:400])
    check("فيه سبرنت", "/sprint alg" in t, t[:500])
    check("فيه جلسة", "/focus alg 25" in t, t[:500])

    # امتحان قريب يرفع الأولوية
    plus.set_subject_conf("fiqh", 2)
    plus.set_exam("fiqh", (dt.date.fromisoformat(plus.today()) + dt.timedelta(days=3)).isoformat())
    rows = plus.conf_plan_rows()
    check("الفقه بقى الأول", rows[0]["sid"] == "fiqh", rows)
    check("فيه سبب امتحان", any("امتحان" in w for w in rows[0]["why"]), rows[0])

    res = plus.handle_command("/confplan")
    check("الأمر شغال", res and "خطة المذاكرة على ثقتك" in res[0], (res or [""])[0][:200])

    # البريف فيه سطر الثقة
    b = plus.brief_text()
    check("البريف فيه الثقة", "أضعف ثقة" in b, b[:600])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات خطة الثقة والبريف ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
