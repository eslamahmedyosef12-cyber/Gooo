#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار لوحة المواد ومقارنة الأسبوعين (البوت الخاص).

    python yosefbot/tests/board_weeks_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-board-")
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
        {"k": "fiqh", "n": "الفقه", "t": "الفقه", "emoji": "📖", "items": [{"t": "درس ١"}, {"t": "درس ٢"}]},
        {"k": "alg", "n": "الجبر", "t": "الجبر", "emoji": "🧮", "items": [{"t": "درس ١"}]},
        {"k": "trig", "n": "المثلثات", "t": "المثلثات", "emoji": "📐", "items": [{"t": "درس ١"}, {"t": "درس ٢"}]},
    ])

    plus.mark("fiqh", "درس ١")
    plus.mark("fiqh", "درس ٢")
    plus.mark("alg", "درس ١")

    text = plus.subjects_board_text()
    check("لوحة المواد فيها النسب", "الفقه" in text and "100%" in text, text[:120])
    check("لوحة المواد فيها الإجمالي", "موادي" in text and "%" in text, text[:60])
    check("المادة اللي خلصت مذكورة", "خلّصت" in text, text[-120:])
    check("المادة اللي ورا مذكورة", "محتاجة شغل" in text, text[-120:])
    kb = plus.subjects_board_kb()
    datas = [b["callback_data"] for row in kb["inline_keyboard"] for b in row]
    check("أزرار المواد", "p:subj:fiqh" in datas, datas)

    # مقارنة الأسبوعين: أضف نشاط الأسبوع ده واللي فات
    today = plus.now_local().date()
    st = plus.load()
    st["minutes_by_day"] = {
        (today - dt.timedelta(days=1)).isoformat(): 30,
        (today - dt.timedelta(days=2)).isoformat(): 20,
        (today - dt.timedelta(days=9)).isoformat(): 10,
    }
    for k, rec in (st.get("items") or {}).items():
        if rec.get("done"):
            rec["done"] = (today - dt.timedelta(days=1)).isoformat()
    plus.save(st)

    d1, m1 = plus._range_done(plus.load(), (today - dt.timedelta(days=6)).isoformat(),
                              today.isoformat())
    d2, m2 = plus._range_done(plus.load(), (today - dt.timedelta(days=13)).isoformat(),
                              (today - dt.timedelta(days=7)).isoformat())
    check("ملفات الأسبوع ده", d1 == 3, d1)
    check("دقايق الأسبوع ده", m1 == 50, m1)
    check("ملفات الأسبوع اللي فات", d2 == 0, d2)
    check("دقايق الأسبوع اللي فات", m2 == 10, m2)

    text = plus.two_weeks_text()
    check("المقارنة فيها الاتنين", "الأسبوع ده" in text and "كان" in text, text[:120])
    check("المقارنة فيها XP", "XP" in text, text)
    check("المقارنة فيها حكم", any(w in text for w in ("أحسن", "أهدى", "نفس المستوى")), text[-80:])

    res = plus.handle_command("/board")
    check("أمر /board", res is not None and "موادي" in res[0], res[0][:40] if res else None)
    res = plus.handle_command("/compare")
    check("أمر /compare", res is not None and "الأسبوع" in res[0], res[0][:40] if res else None)
    res = plus.handle_callback("p:board")
    check("زر لوحة المواد", res is not None and "موادي" in res[0], res[0][:40] if res else None)
    res = plus.handle_callback("p:twoweeks")
    check("زر مقارنة الأسبوعين", res is not None and "كان" in res[0], res[0][:40] if res else None)
    datas = [b["callback_data"] for row in plus.menu_rows() for b in row]
    check("القائمة فيها لوحة المواد", "p:board" in datas, datas)
    check("القائمة فيها المقارنة", "p:twoweeks" in datas, datas)

    print("\n%d فشل" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
