#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار ملاحظات قبل الامتحان /examnotes و درجات الأسبوع /gradeweek (البوت الخاص).

    python yosefbot/tests/examnotes_gradeweek_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-eg-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس %d" % i} for i in range(1, 4)]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس %d" % i} for i in range(1, 3)]},
    ])
    st = plus.load()
    st["notes"] = {}
    st["notes_reviewed"] = {}
    st["notes_srs"] = {}
    st["grades"] = {}
    st["exams"] = {}
    plus.save(st)

    # ---------- ملاحظات قبل الامتحان
    text = plus.exam_notes_text()
    check("النص بيطلب ملاحظة", "/note" in text, text[:250])

    plus.add_note("fiqh", "درس 1", "القاعدة الأساسية")
    plus.add_note("alg", "درس 1", "قانون المساحة")
    plus.set_exam("fiqh", (dt.date.fromisoformat(plus.today()) + dt.timedelta(days=4)).isoformat())

    sid, rows = plus.exam_notes()
    check("أقرب امتحان الفقه", sid == "fiqh", sid)
    check("ملاحظة واحدة", len(rows) == 1 and rows[0]["title"] == "درس 1", rows)

    text = plus.exam_notes_text()
    check("النص فيه المادة", "الفقه" in text, text[:250])
    check("النص فيه الملاحظة", "درس 1" in text, text)
    check("النص فيه ما اتراجعتش", "ما اتراجعتش" in text, text)

    # مادة من غير ملاحظات
    plus.set_exam("alg", (dt.date.fromisoformat(plus.today()) + dt.timedelta(days=1)).isoformat())
    sid, rows = plus.exam_notes()
    check("بقى الجبر الأول", sid == "alg", sid)
    check("مفيش ملاحظات في الجبر", len(rows) == 1 and rows[0]["sid"] == "alg", rows)

    # ---------- درجات الأسبوع
    w = plus.grade_week()
    check("مفيش درجات", w["now"] == 0 and w["before"] == 0, w)
    text = plus.grade_week_text()
    check("النص بيطلب درجة", "/grade" in text, text[:200])

    d = dt.date.fromisoformat(plus.today())
    st = plus.load()
    st["grades"] = {
        "fiqh": [{"s": 18, "m": 20, "w": 0, "t": "شهري", "d": plus.today()}],
        "alg": [{"s": 12, "m": 20, "w": 0, "t": "واجب", "d": plus.today()}],
    }
    plus.save(st)

    w = plus.grade_week()
    check("٢ الأسبوع ده", w["now"] == 2, w)
    check("متوسط ٧٥", int(round(w["now_avg"])) == 75, w)
    check("مفيش قبل", w["before"] == 0, w)

    text = plus.grade_week_text()
    check("النص فيه العدد", "2" in text, text[:300])
    check("النص فيه المتوسط", "متوسطك" in text, text)
    check("النص فيه المواد", "الفقه" in text or "الجبر" in text, text)

    # أسبوع فات
    old = (d - dt.timedelta(days=9)).isoformat()
    st = plus.load()
    st["grades"]["fiqh"].append({"s": 10, "m": 20, "w": 0, "t": "قديم", "d": old})
    plus.save(st)
    w = plus.grade_week()
    check("قبل ١", w["before"] == 1, w)
    check("متوسط قبل ٥٠", int(round(w["before_avg"])) == 50, w)
    text = plus.grade_week_text()
    check("النص فيه الفرق", "الفرق" in text, text)
    check("النص فيه سهم", "🔼" in text or "🔽" in text, text)

    # ---------- الأوامر
    res = plus.handle_command("/examnotes")
    check("الأمر /examnotes شغال", res and res[0] and "ملاحظات قبل الامتحان" in res[0],
          (res or [None])[0])
    res = plus.handle_command("/gradeweek")
    check("الأمر /gradeweek شغال", res and res[0] and "درجاتك الأسبوع" in res[0],
          (res or [None])[0])

    hl = plus.help_text()
    for cmd in ("/examnotes", "/gradeweek"):
        check("الدليل فيه %s" % cmd, cmd in hl, hl[:200])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات ملاحظات الامتحان ودرجات الأسبوع ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
