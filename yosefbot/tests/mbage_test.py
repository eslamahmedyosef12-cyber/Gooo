#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /mbage و /notesexam في البوت الخاص."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-ma-")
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
    d0 = dt.date.fromisoformat(plus.today())

    txt = plus.mb_age_text(plus.load())
    check("من غير غلطات بيقول", "مفيش غلطة مفتوحة" in txt, txt[:140])

    st = plus.load()
    st["mistake_bank"] = [
        {"d": (d0 - dt.timedelta(days=40)).isoformat(), "sid": "fiqh",
         "what": "نسيت التشهد", "why": "", "fixed": ""},
        {"d": (d0 - dt.timedelta(days=3)).isoformat(), "sid": "alg",
         "what": "غلطة جديدة", "why": "", "fixed": ""},
        {"d": (d0 - dt.timedelta(days=50)).isoformat(), "sid": "fiqh",
         "what": "اتصلحت", "why": "", "fixed": plus.today()},
    ]
    plus.save(st)

    rows = plus.mb_age(plus.load())
    check("لقى القديمة بس", len(rows) == 1, rows)
    check("المادة صح", rows[0]["sid"] == "fiqh", rows)
    check("العمر 40", rows[0]["age"] == 40, rows)
    txt = plus.mb_age_text(plus.load())
    check("النص فيه الغلطة", "نسيت التشهد" in txt, txt[:250])
    check("النص فيه العمر", "40" in txt, txt[:250])

    rows = plus.mb_age(plus.load(), 1)
    check("حد أقل بيجيب الاتنين", len(rows) == 2, rows)
    check("الأقدم الأول", rows[0]["age"] >= rows[1]["age"], rows)

    # ملاحظات قبل الامتحان
    txt = plus.notes_exam_text(plus.load())
    check("من غير امتحانات بيقول", "مفيش ملاحظات" in txt, txt[:160])

    st = plus.load()
    st["notes"]["fiqh::الوضوء"] = "ملاحظة مهمة"
    st["notes"]["alg::المعادلات"] = "ملاحظة تانية"
    st["exams"]["fiqh"] = (d0 + dt.timedelta(days=3)).isoformat()
    plus.save(st)

    rows = plus.notes_exam(plus.load())
    check("بس مادة الامتحان", len(rows) == 1, rows)
    check("المادة صح", rows[0]["sid"] == "fiqh", rows)
    check("ما اتراجعتش", rows[0]["never"] is True, rows)
    check("فاضل 3 أيام", rows[0]["days"] == 3, rows)
    txt = plus.notes_exam_text(plus.load())
    check("النص فيه الملاحظة", "الوضوء" in txt, txt[:250])
    check("النص فيه ما اتراجعتش", "ما اتراجعتش" in txt, txt[:300])

    st = plus.load()
    st["notes_reviewed"]["fiqh::الوضوء"] = (d0 - dt.timedelta(days=2)).isoformat()
    plus.save(st)
    txt = plus.notes_exam_text(plus.load())
    check("بيقول آخر مراجعة", "آخر مراجعة" in txt, txt[:300])

    res = plus.handle_command("/mbage")
    check("أمر الغلطات شغال", bool(res and res[0]), (res[0][:60] if res else ""))
    res2 = plus.handle_command("/notesexam")
    check("أمر الملاحظات شغال", bool(res2 and res2[0]), (res2[0][:60] if res2 else ""))

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات الغلطات القديمة والملاحظات قبل الامتحان ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
