#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: مواد من غير درجات /gradesmissing + عمر الغلطات القديمة في /mb (الخاص).

    python yosefbot/tests/gradesmissing_mbage_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-gm-")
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
        {"k": "nahw", "n": "النحو", "items": [{"t": "المرفوعات"}, {"t": "المنصوبات"}]},
        {"k": "sarf", "n": "الصرف", "items": [{"t": "الأفعال"}]},
    ])
    today = plus.now_local().date()

    # ---------- مواد من غير درجات
    rows = plus.grades_missing()
    check("٣ مواد", len(rows) == 3, rows)
    check("كلهم فاضيين", all(r["files"] >= 1 for r in rows), rows)

    txt = plus.grades_missing_text()
    check("عنوان", "مواد من غير درجات" in txt, txt[:150])
    check("فيه العدد", "3</b> مادة" in txt, txt[:200])
    check("فيه الاسم", "النحو" in txt, txt[:400])
    check("فيه التلميح", "/grade " in txt, txt[:600])

    plus.add_grade("fiqh", "18/20", "اختبار")
    rows = plus.grades_missing()
    sids = [r["sid"] for r in rows]
    check("الفقه اتشال", "fiqh" not in sids, sids)
    check("فاضل ٢", len(rows) == 2, rows)

    # امتحان قريب بيبان
    st = plus.load()
    st["exams"] = {"nahw": (today + dt.timedelta(days=4)).isoformat()}
    plus.save(st)
    nahw = [r for r in plus.grades_missing() if r["sid"] == "nahw"][0]
    check("تاريخ الامتحان", nahw["exam"] == (today + dt.timedelta(days=4)).isoformat(), nahw)
    txt = plus.grades_missing_text()
    check("فيه الامتحان", "امتحان" in txt, txt[:500])

    # كل المواد ليها درجات
    plus.add_grade("nahw", "15/20", "")
    plus.add_grade("sarf", "16/20", "")
    txt = plus.grades_missing_text()
    check("كله له درجات", "كل موادك فيها درجات" in txt, txt[:200])

    # ---------- عمر الغلطة القديمة في /mb
    old = (today - dt.timedelta(days=20)).isoformat()
    plus.add_mistake_item("fiqh", "غلطة قديمة", "نسيان", st=plus.load())
    st = plus.load()
    st["mistake_bank"][-1]["d"] = old
    plus.save(st)
    plus.add_mistake_item("nahw", "غلطة جديدة", "", st=plus.load())

    txt = plus.mistake_bank_text()
    check("فيه القديمة", "غلطة قديمة" in txt, txt[:400])
    check("عليها عمر", "⏳20 يوم" in txt, txt[:500])
    check("الجديدة من غير عمر", "غلطة جديدة" in txt, txt[:600])

    # ---------- من الأوامر
    out = plus.handle_command("/gradesmissing")
    check("أمر gradesmissing", out and "مواد من غير درجات" in out[0], (out or [None])[0])
    out = plus.handle_command("/مواد_من_غير_درجات")
    check("العربي مواد", out and "مواد من غير درجات" in out[0], (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه gradesmissing", "/gradesmissing" in h, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات المواد-من-غير-درجات وعمر-الغلطات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
