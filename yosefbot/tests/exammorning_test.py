#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /exammorning و /examfeel في البوت الخاص."""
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


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}]},
    ])
    d0 = dt.date.fromisoformat(plus.today())

    txt = plus.exam_morning_text()
    check("من غير امتحان قريب بيقول", "مفيش امتحان" in txt, txt[:140])

    st = plus.load()
    st["exams"]["fiqh"] = d0.isoformat()
    st["exams"]["alg"] = (d0 + dt.timedelta(days=9)).isoformat()
    st["exam_info"]["fiqh"] = {"time": "09:00", "place": "قاعة 3"}
    st["exam_kit"] = [{"t": "قلم", "done": True}, {"t": "آلة حاسبة", "done": False}]
    st["mistake_bank"] = [{"d": plus.today(), "sid": "fiqh",
                           "what": "نسيت التشهد", "why": "", "fixed": ""}]
    plus.save(st)

    d = plus.exam_morning()
    check("لقى امتحان النهارده", d is not None and d["sid"] == "fiqh", d)
    check("الوقت اتقرأ", d["time"] == "09:00", d)
    check("المكان اتقرأ", d["place"] == "قاعة 3", d)
    check("الشنطة ناقصة", d["kit_left"] == ["آلة حاسبة"], d)
    check("فيه غلطة", len(d["mistakes"]) == 1, d)

    txt = plus.exam_morning_text()
    check("النص فيه النهارده", "النهارده" in txt, txt[:200])
    check("النص فيه الوقت", "09:00" in txt, txt[:250])
    check("النص فيه الناقص", "آلة حاسبة" in txt, txt[:350])
    check("النص فيه الغلطة", "التشهد" in txt, txt[:400])

    d = plus.exam_morning("alg")
    check("بمادة محددة", d is not None and d["sid"] == "alg", d)
    check("فاضل 9 أيام", d["days"] == 9, d)

    # الإحساس
    txt = plus.exam_feel_text(plus.load())
    check("من غير إحساس بيقول", "مسجلتش إحساسك" in txt, txt[:140])

    ok, msg = plus.exam_feel_set("fiqh", "صعب", st=plus.load())
    check("اتسجل", ok and "صعب" in msg, msg[:120])
    ok2, msg2 = plus.exam_feel_set("fiqh", "كلام", st=plus.load())
    check("إحساس غلط مرفوض", not ok2, msg2[:100])
    ok3, _m3 = plus.exam_feel_set("xxx", "سهل", st=plus.load())
    check("مادة غلط مرفوضة", not ok3, _m3[:80])

    rows = plus.exam_feel_rows(plus.load())
    check("فيه صف", len(rows) == 1 and rows[0]["sid"] == "fiqh", rows)
    check("النتيجة لسه", rows[0]["pct"] is None, rows)

    st = plus.load()
    st["exam_results"]["fiqh"] = [{"d": plus.today(), "s": 16, "m": 20}]
    plus.save(st)
    txt = plus.exam_feel_text(plus.load())
    check("بيقول أحسن من إحساسك", "أحسن من إحساسك" in txt, txt[:250])

    res = plus.handle_command("/exammorning")
    check("أمر الصباح شغال", bool(res and res[0]), (res[0][:60] if res else ""))
    res2 = plus.handle_command("/examfeel")
    check("أمر الإحساس شغال", bool(res2 and res2[0]), (res2[0][:60] if res2 else ""))
    res3 = plus.handle_command("/examfeel fiqh سهل")
    check("تسجيل الإحساس بالأمر", bool(res3 and "سهل" in res3[0]), (res3[0][:60] if res3 else ""))

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات صباح الامتحان والإحساس ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
