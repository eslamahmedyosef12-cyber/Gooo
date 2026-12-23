#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار المعدل التراكمي ومشاركة تقرير الشهر (البوت الخاص).

    python yosefbot/tests/gpa_share_test.py
"""
import os
import sys
import tempfile
from pathlib import Path
from urllib.parse import unquote

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-gpa-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس ١"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس ١"}]},
    ])

    check("مفيش معدل في الأول", "مفيش درجات" in plus.gpa_text(), plus.gpa_text()[:40])
    plus.add_grade("fiqh", "18/20")
    plus.add_grade("alg", "10/20")
    rows = plus.gpa_rows()
    check("مادتين في المعدل", len(rows) == 2, rows)
    check("المعدل البسيط", abs((plus.gpa_value() or 0) - 70) < 0.5, plus.gpa_value())

    ok, msg = plus.set_subject_weight("fiqh", 3)
    check("تغيير الوزن", ok and "3" in msg, msg)
    check("الوزن اتخزن", plus.subject_weight("fiqh") == 3, plus.subject_weight("fiqh"))
    # (90*3 + 50*1) / 4 = 80
    check("المعدل المرجّح", abs((plus.gpa_value() or 0) - 80) < 0.5, plus.gpa_value())
    ok, msg = plus.set_subject_weight("fiqh", 0)
    check("وزن صفر مرفوض", not ok, msg)
    ok, msg = plus.set_subject_weight("nope", 2)
    check("مادة غلط", not ok, msg)

    txt = plus.gpa_text()
    check("نص المعدل", "المعدل التراكمي" in txt and "80%" in txt, txt[:100])
    check("نص فيه التقدير", plus.grade_label(80) in txt, txt[:120])
    check("نص فيه أقوى مادة", "أقوى مادة" in txt, txt)

    res = plus.handle_command("/gpa")
    check("أمر /gpa", res is not None and "المعدل" in res[0], res[0][:40] if res else None)
    res = plus.handle_command("/gpa alg 2")
    check("أمر /gpa بالوزن", res is not None and "وزن" in res[0], res[0][:40] if res else None)
    check("الوزن اتغير", plus.subject_weight("alg") == 2, plus.subject_weight("alg"))
    res = plus.handle_callback("p:gpa")
    check("زر المعدل", res is not None and "المعدل" in res[0], res[0][:40] if res else None)

    # مشاركة تقرير الشهر
    plus.mark("fiqh", "درس ١")
    url, body = plus.month_share_url()
    check("لينك واتساب للتقرير", url.startswith("https://wa.me/?text="), url[:40])
    check("نص التقرير فيه ملفات", "ملفات" in body, body[:60])
    decoded = unquote(url.split("text=", 1)[1])
    check("اللينك بيرجع نفس النص", "ملفات" in decoded, decoded[:60])
    res = plus.handle_callback("p:monthshare")
    check("زر مشاركة التقرير", res is not None and "جاهز" in res[0], res[0][:40] if res else None)
    res = plus.handle_callback("p:month")
    datas = [b["callback_data"] for row in res[1]["inline_keyboard"] for b in row]
    check("تقرير الشهر فيه زر مشاركة", "p:monthshare" in datas, datas)

    datas = [b["callback_data"] for row in plus.menu_rows() for b in row]
    check("القائمة فيها المعدل", "p:gpa" in datas, datas)

    print("\n%d فشل" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
