#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار امتحانات عدّت /examcheck وطاقتك /mood (البوت الخاص).

    python yosefbot/tests/examcheck_mood_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-em-")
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


def reset():
    st = plus.load()
    st["exams"] = {}
    st["exam_results"] = {}
    st["mood"] = {}
    st["minutes_by_day"] = {}
    plus.save(st)
    return plus.load()


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس %d" % i} for i in range(1, 3)]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس %d" % i} for i in range(1, 3)]},
    ])
    reset()

    today = plus.now_local().date()
    past = (today - dt.timedelta(days=3)).isoformat()
    future = (today + dt.timedelta(days=5)).isoformat()

    # ---------- مفيش امتحانات قديمة
    check("مفيش قديم", plus.past_exams() == [], plus.past_exams())
    text = plus.examcheck_text()
    check("النص بيقول تمام", "كله تمام" in text, text[:150])

    # ---------- امتحان جاي مش داخل
    st = plus.load()
    st["exams"] = {"alg": future}
    plus.save(st)
    check("الجاي مش داخل", plus.past_exams() == [], plus.past_exams())

    # ---------- امتحان عدّى من غير نتيجة
    st = plus.load()
    st["exams"]["fiqh"] = past
    plus.save(st)
    rows = plus.past_exams()
    check("واحد قديم", len(rows) == 1 and rows[0]["k"] == "fiqh", rows)
    check("محتاج نتيجة", rows[0]["recorded"] is False, rows[0])
    check("عدد الأيام", rows[0]["gap"] == 3, rows[0])

    text = plus.examcheck_text()
    check("النص فيه محتاجة نتيجة", "محتاجة نتيجة" in text, text[:300])
    check("النص فيه الفقه", "الفقه" in text, text)
    check("النص بيوجه للأمر", "/examresult fiqh" in text, text)
    kb = plus.examcheck_kb()
    datas = [b["callback_data"] for row in kb["inline_keyboard"] for b in row]
    check("مفيش زرار مسح للي مالوش نتيجة",
          not any(d.startswith("p:examclear:fiqh") for d in datas), datas)

    # ---------- بعد ما تسجل النتيجة
    plus.add_exam_result("fiqh", 17, 20)
    rows = plus.past_exams()
    check("بقى متسجل", rows[0]["recorded"] is True, rows[0])
    text = plus.examcheck_text()
    check("النص فيه نتايجها متسجلة", "نتايجها متسجلة" in text, text)
    kb = plus.examcheck_kb()
    datas = [b["callback_data"] for row in kb["inline_keyboard"] for b in row]
    check("زرار المسح ظهر", "p:examclear:fiqh" in datas, datas)

    cb = plus.handle_callback("p:examclear:fiqh")
    check("المسح شغال", cb is not None and cb[0] is not None, cb and cb[0][:60])
    check("الامتحان اتمسح", "fiqh" not in (plus.load().get("exams") or {}), plus.load().get("exams"))

    # ---------- الطاقة
    check("مفيش طاقة", plus.mood_rows() == [], plus.mood_rows())
    text = plus.mood_text()
    check("النص بيشرح", "/mood" in text, text[:150])

    ok, msg = plus.set_mood(4)
    check("الطاقة اتسجلت", ok and plus.load()["mood"][plus.today()] == 4, msg)
    ok2, _m = plus.set_mood(9)
    check("رقم غلط مرفوض", not ok2, ok2)
    ok3, _m = plus.set_mood("x")
    check("مش رقم مرفوض", not ok3, ok3)

    st = plus.load()
    st["minutes_by_day"] = {plus.today(): 40}
    for i, (m, mins) in enumerate([(5, 80), (5, 70), (2, 10), (1, 20)]):
        day = (today - dt.timedelta(days=i + 1)).isoformat()
        st["mood"][day] = m
        st["minutes_by_day"][day] = mins
    plus.save(st)

    rows = plus.mood_rows()
    check("٥ أيام مسجلة", len(rows) == 5, len(rows))
    check("النهارده في الأول", rows[0]["d"] == plus.today(), rows[0])

    text = plus.mood_text()
    check("النص فيه طاقة عالية", "طاقة عالية" in text, text[:400])
    check("النص فيه دقيقة تركيز", "دقيقة تركيز" in text, text)
    check("النص فيه مقارنة", "المتوسط" in text, text)
    check("النص بيقول بتذاكر أكتر", "بتذاكر أكتر" in text, text)
    check("النص فيه متوسط ٦٣", "63" in text, text)
    check("النص فيه ١٥", "15" in text, text)

    # ---------- الأوامر والأزرار
    res = plus.handle_command("/mood 3")
    check("الأمر /mood شغال", res is not None and res[0] and "سجلت طاقتك" in res[0],
          (res or [None])[0])
    res = plus.handle_command("/examcheck")
    check("الأمر /examcheck شغال", res is not None and res[0] and "عدّت" in res[0],
          (res or [None])[0])
    cb = plus.handle_callback("p:mood:5")
    check("زرار الطاقة شغال", plus.load()["mood"][plus.today()] == 5, cb and cb[0][:60])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات امتحانات عدّت وطاقتك ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
