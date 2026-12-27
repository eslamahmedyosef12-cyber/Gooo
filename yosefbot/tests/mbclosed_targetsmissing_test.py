#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: غلطات قفلتها /mbclosed + مواد من غير هدف /targetsmissing (الخاص).

    python yosefbot/tests/mbclosed_targetsmissing_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-mb-")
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
        {"k": "sarf", "n": "الصرف", "items": [{"t": "الأفعال"}]},
    ])
    today = plus.now_local().date()

    # ---------- غلطات مقفولة
    rows = plus.mb_closed()
    check("مفيش مقفول", rows == [], rows)
    txt = plus.mb_closed_text()
    check("رسالة فاضية", "مفيش غلطات مقفولة" in txt, txt[:150])

    old_day = (today - dt.timedelta(days=40)).isoformat()
    st = plus.load()
    st["mistake_bank"] = [
        {"d": today.isoformat(), "sid": "fiqh", "what": "ترتيب الخطوات", "why": "نسيان",
         "fixed": today.isoformat()},
        {"d": today.isoformat(), "sid": "nahw", "what": "الفاعل", "why": "", "fixed": ""},
        {"d": old_day, "sid": "sarf", "what": "قديم", "why": "فهم", "fixed": old_day},
    ]
    plus.save(st)

    rows = plus.mb_closed(30)
    check("واحد مقفول", len(rows) == 1, rows)
    check("المادة صح", rows[0]["name"] == "الفقه", rows[0])
    check("السبب", rows[0]["why"] == "نسيان", rows[0])

    txt = plus.mb_closed_text(30)
    check("عنوان", "غلطات قفلتها" in txt, txt[:150])
    check("فيه العدد", "1</b> غلطة" in txt, txt[:200])
    check("فيه النص", "ترتيب الخطوات" in txt, txt[:400])
    check("فيه التلميح", "/mbcauses" in txt, txt[:500])

    rows = plus.mb_closed(60)
    check("٦٠ يوم بيجيب القديم", len(rows) == 2, rows)

    # ---------- مواد من غير هدف
    plus.set_target("fiqh", 90)
    rows = plus.targets_missing()
    sids = [r["sid"] for r in rows]
    check("الفقه مش موجود", "fiqh" not in sids, sids)
    check("النحو والصرف موجودين", "nahw" in sids and "sarf" in sids, sids)

    txt = plus.targets_missing_text()
    check("عنوان", "مواد من غير هدف" in txt, txt[:150])
    check("فيه العدد", "2</b> مادة" in txt, txt[:200])
    check("فيه الاسم", "النحو" in txt, txt[:400])
    check("فيه التلميح", "/target " in txt, txt[:600])

    # مع درجة أخيرة
    plus.add_grade("nahw", "14/20", "اختبار")
    rows = plus.targets_missing()
    nahw = [r for r in rows if r["sid"] == "nahw"][0]
    check("نسبة آخر درجة", nahw["pct"] == 70, nahw)
    txt = plus.targets_missing_text()
    check("فيه النسبة", "70%" in txt, txt[:500])

    # كل المواد ليها هدف
    plus.set_target("nahw", 85)
    plus.set_target("sarf", 80)
    txt = plus.targets_missing_text()
    check("كله ليه هدف", "كل موادك ليها هدف" in txt, txt[:200])

    # ---------- من الأوامر
    out = plus.handle_command("/mbclosed")
    check("أمر mbclosed", out and "غلطات قفلتها" in out[0], (out or [None])[0])
    out = plus.handle_command("/غلطات_قفلتها")
    check("العربي غلطات", out and "غلطات قفلتها" in out[0], (out or [None])[0])
    out = plus.handle_command("/targetsmissing")
    check("أمر targetsmissing", out and "مواد من غير هدف" in out[0], (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه mbclosed", "/mbclosed" in h, "")
    check("الدليل فيه targetsmissing", "/targetsmissing" in h, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات غلطات-مقفولة والمواد-من-غير-هدف ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
