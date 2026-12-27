#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: خطتك وامتحاناتك كملفات CSV /plancsv و /examscsv (الخاص).

    python yosefbot/tests/plancsv_examscsv_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-cs-")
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
    today = plus.now_local().date()
    d1 = today.isoformat()
    d2 = (today + dt.timedelta(days=2)).isoformat()

    # ---------- خطة فاضية
    data = plus.plan_csv().decode("utf-8").strip()
    check("هيدر الخطة", data == "day,subject,file,done", data[:80])

    st = plus.load()
    st["plan_assigned"] = {"fiqh::الوضوء": d1, "nahw::المرفوعات": d2}
    plus.save(st)
    plus.mark("fiqh", "الوضوء")

    rows = plus.plan_csv().decode("utf-8").strip().splitlines()
    check("هيدر + ٢", len(rows) == 3, rows)
    check("ترتيب بالأيام", rows[1].startswith('"%s"' % d1), rows[1])
    check("فيه خلص", rows[1].endswith(",1"), rows[1])
    check("فيه مش خلص", rows[2].endswith(",0"), rows[2])
    check("فيه المادة", "النحو" in rows[2], rows[2])

    # علامات تنصيص في اسم الملف
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": 'ملف "مهم"'}]},
    ])
    st = plus.load()
    st["plan_assigned"] = {'fiqh::ملف "مهم"': d1}
    plus.save(st)
    rows = plus.plan_csv().decode("utf-8").strip().splitlines()
    check("التنصيص متنضف", '"مهم"' not in rows[1] and "مهم" in rows[1], rows[1])

    # ---------- امتحانات
    data = plus.exams_csv().decode("utf-8").strip()
    check("هيدر الامتحانات", data == "subject,code,date,days_left", data[:80])

    st = plus.load()
    st["exams"] = {"fiqh": d2}
    plus.save(st)
    rows = plus.exams_csv().decode("utf-8").strip().splitlines()
    check("امتحان واحد", len(rows) == 2, rows)
    check("فيه الاسم", "الفقه" in rows[1], rows[1])
    check("فيه الكود", '"fiqh"' in rows[1], rows[1])
    check("فيه الأيام", rows[1].endswith(",2"), rows[1])

    # ---------- من الأوامر
    out = plus.handle_command("/plancsv")
    check("أمر plancsv", out and out[2] == "plancsv", (out or [None])[0:3])
    out = plus.handle_command("/خطتي_كملف")
    check("العربي خطتي_كملف", out and out[2] == "plancsv", (out or [None])[0:3])
    out = plus.handle_command("/examscsv")
    check("أمر examscsv", out and out[2] == "examscsv", (out or [None])[0:3])
    out = plus.handle_command("/امتحاناتي_كملف")
    check("العربي امتحاناتي_كملف", out and out[2] == "examscsv", (out or [None])[0:3])

    h = plus.help_text()
    check("الدليل فيه plancsv", "/plancsv" in h, "")
    check("الدليل فيه examscsv", "/examscsv" in h, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات ملفات الخطة والامتحانات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
