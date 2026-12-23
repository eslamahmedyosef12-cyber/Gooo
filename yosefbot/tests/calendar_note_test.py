#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار تقويم الشهر والملاحظة السريعة (البوت الخاص).

    python yosefbot/tests/calendar_note_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-cal-")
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
        {"k": "fiqh", "t": "الفقه", "items": [{"t": "درس ١"}, {"t": "درس ٢"}]},
        {"k": "alg", "t": "الجبر", "items": [{"t": "درس ١"}]},
    ])

    today = plus.now_local().date()
    exam_day = today.replace(day=min(28, today.day))  # نفس الشهر
    plus.set_exam("fiqh", exam_day.isoformat())
    plus.mark("alg", "درس ١")

    cal = plus.month_calendar()
    check("التقويم بيغطي الشهر", cal["days"] in (28, 29, 30, 31), cal["days"])
    check("امتحان الشهر اتلقط", cal["exams"], cal["exams"])
    check("أيام المذاكرة اتلقطت", cal["done_days"], cal["done_days"])

    text = plus.calendar_text()
    check("نص التقويم فيه اسم الشهر", any(m in text for m in plus.MONTHS_AR), text[:40])
    check("نص التقويم فيه علامة امتحان", "❗" in text, text[:200])
    check("نص التقويم فيه علامة مذاكرة", "✓" in text, text[:200])
    check("نص التقويم فيه قائمة الامتحانات", "امتحانات الشهر" in text, text[-200:])

    import datetime as _d
    dec = plus.month_calendar(when=_d.date(2026, 12, 15))
    check("التقويم متظبط على أيام الأسبوع", dec["start_weekday"] == 2, dec["start_weekday"])
    jan = plus.month_calendar(when=_d.date(2027, 1, 15))
    check("يناير ٢٠٢٧ بيبدأ جمعة", jan["start_weekday"] == 5, jan["start_weekday"])

    other = today.replace(year=today.year + 1, month=1, day=15)
    cal2 = plus.month_calendar(when=other)
    check("شهر تاني من غير امتحانات", not cal2["exams"], cal2["exams"])

    # ملاحظة سريعة
    ok, msg = plus.add_quick_note("fiqh", "راجع الباب التاني قبل الامتحان")
    check("إضافة ملاحظة", ok and "اتحفظت" in msg, msg)
    ok, msg = plus.add_quick_note("fiqh", "")
    check("ملاحظة فاضية مرفوضة", not ok, msg)
    ok, msg = plus.add_quick_note("nope", "كلام")
    check("مادة غلط مرفوضة", not ok, msg)
    notes = plus.subject_notes("fiqh")
    check("الملاحظة اتحفظت", len(notes) == 1 and "الباب التاني" in notes[0], notes)
    txt = plus.subject_summary_text("fiqh")
    check("الملاحظة ظاهرة في المادة", "ملاحظات سريعة" in txt, txt[-200:])
    res = plus.handle_command("/note fiqh ملاحظة تانية")
    check("أمر /note", res is not None and "اتحفظت" in res[0], res[0][:40] if res else None)
    check("التاني اتضاف", len(plus.subject_notes("fiqh")) == 2, plus.subject_notes("fiqh"))
    res = plus.handle_command("/cal")
    check("أمر /cal", res is not None and "❗" in res[0], res[0][:40] if res else None)
    res = plus.handle_callback("p:cal")
    check("زر التقويم", res is not None and "امتحانات" in res[0], res[0][:40] if res else None)
    res = plus.handle_callback("p:quicknote")
    check("زر الملاحظة السريعة", res is not None and "/note" in res[0], res[0][:40] if res else None)
    datas = [b["callback_data"] for row in plus.menu_rows() for b in row]
    check("القائمة فيها التقويم", "p:cal" in datas, datas)
    check("القائمة فيها الملاحظة", "p:quicknote" in datas, datas)

    print("\n%d فشل" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
