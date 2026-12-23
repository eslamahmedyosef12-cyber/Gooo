#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار هدف اليوم وجاهزية الامتحان في البوت الخاص.

    python yosefbot/tests/goal_ready_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-goal-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس ١"}, {"t": "درس ٢"}, {"t": "درس ٣"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس ١"}, {"t": "درس ٢"}]},
    ])

    # هدف اليوم
    check("الهدف الافتراضي", plus.daily_goal_files() == 1, plus.daily_goal_files())
    ok, msg = plus.set_daily_goal_files(2)
    check("تغيير الهدف", ok and "2" in msg, msg)
    check("الهدف اتخزن", plus.daily_goal_files() == 2, plus.daily_goal_files())
    ok, msg = plus.set_daily_goal_files(0)
    check("هدف صفر مرفوض", not ok, msg)
    ok, msg = plus.set_daily_goal_files(20)
    check("هدف كبير مرفوض", not ok, msg)

    check("مفيش إنجاز لسه", plus.done_today() == 0, plus.done_today())
    plus.mark("fiqh", "درس ١")
    check("ملف اتخلص النهارده", plus.done_today() == 1, plus.done_today())
    text, kb = plus.goal_text_daily()
    check("شاشة الهدف", "هدف اليوم" in text and "1/2" in text, text[:80])
    check("فاضل ملف", "فاضل" in text, text)
    plus.mark("fiqh", "درس ٢")
    text, kb = plus.goal_text_daily()
    check("الهدف اتحقق", "خلّصت هدفك" in text, text[:100])
    datas = [b["callback_data"] for row in kb["inline_keyboard"] for b in row]
    check("أزرار الأهداف", "p:dgoal:1" in datas and "p:dgoal:3" in datas, datas)

    res = plus.handle_command("/goal 3")
    check("أمر /goal", res is not None and "3" in res[0], res[0][:40] if res else None)
    res = plus.handle_callback("p:dgoal:2")
    check("زر هدف ٢", res is not None and "هدف اليوم" in res[0], res[0][:40] if res else None)
    check("الهدف بقى ٢", plus.daily_goal_files() == 2, plus.daily_goal_files())

    # الجاهزية
    check("جاهزية فاضية", "مفيش امتحانات" in plus.readiness_text())
    today = plus.now_local().date()
    plus.set_exam("fiqh", (today + dt.timedelta(days=2)).isoformat())
    plus.set_exam("alg", (today + dt.timedelta(days=10)).isoformat())
    rows = plus.readiness_rows()
    check("مادتين في الجاهزية", len(rows) == 2, rows)
    fiqh = [r for r in rows if r["k"] == "fiqh"][0]
    check("حساب الفقه", fiqh["rem"] == 1 and fiqh["left"] == 2 and fiqh["pct"] == 67, fiqh)
    check("السرعة المطلوبة", abs(fiqh["per_day"] - 0.5) < 0.01, fiqh["per_day"])
    text = plus.readiness_text()
    check("نص الجاهزية فيه المواد", "الفقه" in text and "الجبر" in text, text[:120])
    check("نص الجاهزية فيه الأيام", "فاضل" in text, text)
    check("نص الجاهزية فيه توصية", any(w in text for w in ("جاهز", "محتاج", "يكفّي")), text[-160:])
    check("الترتيب بالأقرب", rows[0]["k"] == "fiqh", [r["k"] for r in rows])

    res = plus.handle_command("/ready")
    check("أمر /ready", res is not None and "جاهزيتي" in res[0], res[0][:40] if res else None)
    res = plus.handle_callback("p:ready")
    check("زر جاهزيتي", res is not None and "جاهزيتي" in res[0], res[0][:40] if res else None)
    datas = [b["callback_data"] for row in plus.menu_rows() for b in row]
    check("القائمة فيها هدف اليوم", "p:dgoal" in datas, datas)
    check("القائمة فيها الجاهزية", "p:ready" in datas, datas)

    print("\n%d فشل" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
