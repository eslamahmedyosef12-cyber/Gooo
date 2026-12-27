#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: توقع درجتك الجاية /gradepred (البوت الخاص).

    python yosefbot/tests/gradepred_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-gp-")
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
        {"k": "nahw", "n": "النحو", "items": [{"t": "المرفوعات"}]},
        {"k": "sarf", "n": "الصرف", "items": [{"t": "الأفعال"}]},
    ])

    rows = plus.grade_predict()
    check("مفيش توقعات", rows == [], rows)
    txt = plus.grade_predict_text()
    check("رسالة فاضية", "مفيش درجات كفاية" in txt, txt[:150])

    plus.add_grade("fiqh", "10/20", "")
    plus.add_grade("fiqh", "14/20", "")
    plus.add_grade("fiqh", "18/20", "")
    rows = plus.grade_predict()
    fiqh = [r for r in rows if r["sid"] == "fiqh"][0]
    # (50*1 + 70*2 + 90*3)/6 = 76.67
    check("التوقع ٧٧", fiqh["pred"] == 77, fiqh)
    check("آخر درجة ٩٠", fiqh["last"] == 90, fiqh)
    check("٣ درجات", fiqh["n"] == 3, fiqh)

    # درجة واحدة
    plus.add_grade("nahw", "12/20", "")
    nahw = [r for r in plus.grade_predict() if r["sid"] == "nahw"][0]
    check("درجة واحدة = ٦٠", nahw["pred"] == 60 and nahw["last"] == 60, nahw)

    # هدف بعيد
    plus.set_target("nahw", 90)
    plus.set_target("fiqh", 75)
    rows = plus.grade_predict()
    check("ترتيب بالأقل", rows[0]["sid"] == "nahw", rows)
    txt = plus.grade_predict_text()
    check("عنوان", "توقع درجتك الجاية" in txt, txt[:150])
    check("فيه الفقه", "الفقه" in txt, txt[:400])
    check("فوق الهدف", "فوق هدفك" in txt, txt[:500])
    check("بعيد عن الهدف", "بعيد عن هدفك" in txt, txt[:500])
    check("فيه التلميح", "/gradebook" in txt, txt[:600])

    # مادة بدون درجات متظهرش
    check("الصرف مش موجود", all(r["sid"] != "sarf" for r in rows), rows)

    # ---------- من الأوامر
    out = plus.handle_command("/gradepred")
    check("أمر gradepred", out and "توقع درجتك الجاية" in out[0], (out or [None])[0])
    out = plus.handle_command("/توقع_درجتي")
    check("العربي توقع", out and "توقع درجتك الجاية" in out[0], (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه gradepred", "/gradepred" in h, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات توقع-الدرجة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
