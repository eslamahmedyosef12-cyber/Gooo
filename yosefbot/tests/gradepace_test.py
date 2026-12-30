#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /gradepace + /mbweek في البوت الخاص."""
import datetime as dt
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
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}]},
    ])
    t = plus.now_local().date()

    # ---------- 1) إيقاع الدرجات قبل الامتحان
    txt = plus.grade_pace_text(plus.load())
    check("من غير بيانات بيقول", "/grade fiqh" in txt, txt[:220])

    st = plus.load()
    st["exams"] = {"fiqh": (t + dt.timedelta(days=5)).isoformat(),
                   "alg": (t + dt.timedelta(days=30)).isoformat()}
    st["grades"] = {"fiqh": [{"s": 18, "m": 20, "w": 0, "t": "أ", "d": t.isoformat()}]}
    plus.save(st)

    rows = plus.grade_pace_rows(plus.load())
    check("مادتين", len(rows) == 2, rows)
    check("الأقرب الأول", rows[0]["sid"] == "fiqh", rows[0])
    check("فاضل ٥ أيام", rows[0]["days"] == 5, rows[0])
    check("درجة واحدة", rows[0]["n"] == 1, rows[0])
    check("الجبر مفيش درجات", rows[1]["n"] == 0, rows[1])

    txt = plus.grade_pace_text(plus.load())
    check("النص فيه بعد ٥", "بعد 5 يوم" in txt, txt[:400])

    # مادة قريبة بدون درجات → تحذير
    st = plus.load()
    st["exams"]["alg"] = (t + dt.timedelta(days=3)).isoformat()
    plus.save(st)
    txt = plus.grade_pace_text(plus.load())
    check("بيحذر من مادة بدون درجات", "مفيش فيها ولا درجة" in txt, txt[:600])

    # ---------- 2) أخطاء بنك الغلطات أسبوع بأسبوع
    st = plus.load()
    st["mistake_bank"] = [
        {"d": t.isoformat(), "sid": "fiqh", "what": "غ١"},
        {"d": (t - dt.timedelta(days=9)).isoformat(), "sid": "alg", "what": "غ٢"},
        {"d": (t - dt.timedelta(days=9)).isoformat(), "sid": "alg", "what": "غ٣"},
    ]
    plus.save(st)

    rows = plus.mb_week_rows(plus.load())
    check("٦ أسابيع", len(rows) == 6, len(rows))
    check("الأسبوع ده ١", rows[0]["n"] == 1, rows[0])
    check("اللي فات ٢", rows[1]["n"] == 2, rows[1])
    txt = plus.mb_week_text(plus.load())
    check("النص فيه أقل", "أقل من الأسبوع" in txt, txt[:500])

    res = plus.handle_command("/gradepace")
    check("أمر الإيقاع شغال", bool(res and res[0]), res)
    res2 = plus.handle_command("/mbweek")
    check("أمر الأسبوع شغال", bool(res2 and res2[0]), res2)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات إيقاع الدرجات وأخطاء الأسبوع ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
