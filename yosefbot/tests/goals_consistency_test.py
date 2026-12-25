#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار كل أهدافك /goals وانتظامك /consistency (البوت الخاص).

    python yosefbot/tests/goals_consistency_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-gc-")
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
    st["items"] = {}
    st["grades"] = {}
    st["targets"] = {}
    st["daily_goal"] = {"files": 1}
    st["focus_goal"] = 0
    st["focus_goal_week"] = 0
    st["files_week_goal"] = 0
    st["minutes_by_day"] = {}
    st["streak"] = 0
    st["best_streak"] = 0
    plus.save(st)
    return plus.load()


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس %d" % i} for i in range(1, 4)]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس %d" % i} for i in range(1, 3)]},
    ])
    reset()

    # ---------- أهداف فاضية
    d = plus.goals_overview()
    check("مفيش أهداف", d["files_goal"] == 1 and d["focus_goal"] == 0, d)
    text = plus.goals_text()
    check("النص بيشرح", "أهدافك كلها" in text, text[:120])

    # ---------- ملفات النهارده
    plus.mark("fiqh", "درس 1")
    d = plus.goals_overview()
    check("ملف واحد النهارده", d["files_done"] == 1, d)
    text = plus.goals_text()
    check("النص فيه ملفات النهارده", "ملفات النهارده" in text, text)
    check("النص فيه ١/١", "1/1" in text, text)

    # ---------- تركيز اليوم والأسبوع
    st = plus.load()
    st["focus_goal"] = 30
    st["focus_goal_week"] = 300
    st["minutes_by_day"] = {plus.today(): 20}
    plus.save(st)
    text = plus.goals_text()
    check("النص فيه تركيز النهارده", "تركيز النهارده" in text, text)
    check("النص فيه ٢٠/٣٠", "20/30" in text, text)
    check("النص فيه تركيز الأسبوع", "تركيز الأسبوع" in text, text)

    # ---------- ملفات الأسبوع
    st = plus.load()
    st["files_week_goal"] = 5
    plus.save(st)
    text = plus.goals_text()
    check("النص فيه ملفات الأسبوع", "ملفات الأسبوع" in text, text)

    # ---------- أهداف المواد
    plus.add_grade("alg", "10/20")     # 50%
    plus.set_target("alg", "80")
    plus.set_target("fiqh", "90")      # مفيش درجات
    text = plus.goals_text()
    check("النص فيه أهداف المواد", "أهداف المواد" in text, text)
    check("النص فيه الجبر ٥٠", "50%" in text, text)
    check("النص فيه فاضل ٣٠", "فاضل 30%" in text, text)
    check("النص فيه مفيش درجات", "مفيش درجات" in text, text)

    # ---------- السلسلة
    st = plus.load()
    st["streak"] = 3
    st["best_streak"] = 7
    plus.save(st)
    text = plus.goals_text()
    check("النص فيه السلسلة", "السلسلة" in text and "7" in text, text)
    check("النص فيه أوامر التعديل", "/dgoal" in text, text)

    # ---------- انتظامك
    rows = plus.consistency()
    check("٤ أسابيع", len(rows) == 4, len(rows))
    check("الأسابيع مرتبة", rows[0]["start"] > rows[1]["start"], [r["start"] for r in rows])
    check("كل أسبوع ٧ أيام", all(
        (dt.date.fromisoformat(r["end"]) - dt.date.fromisoformat(r["start"])).days == 6
        for r in rows), rows)

    text = plus.consistency_text()
    check("النص فيه الأسبوع ده", "الأسبوع ده" in text, text[:300])

    # ---------- نشاط في أسبوعين مختلفين
    st = plus.load()
    t = plus.now_local().date()
    this_week = plus.week_start_sat(t)
    prev_week = this_week - dt.timedelta(days=7)
    st["minutes_by_day"] = {
        (this_week + dt.timedelta(days=0)).isoformat(): 30,
        (this_week + dt.timedelta(days=1)).isoformat(): 20,
        (prev_week + dt.timedelta(days=2)).isoformat(): 45,
    }
    plus.save(st)
    rows = plus.consistency()
    # الأيام المتوقعة = أيام الدقايق + يوم الملف اللي اتعلّم فوق، من غير تكرار
    want_days = {(this_week + dt.timedelta(days=0)).isoformat(),
                 (this_week + dt.timedelta(days=1)).isoformat(),
                 t.isoformat()}
    want_days = {d for d in want_days
                 if rows[0]["start"] <= d <= rows[0]["end"]}
    check("أسبوعين فيه نشاط",
          rows[0]["days"] == len(want_days) and rows[1]["days"] == 1,
          [(r["days"], r["minutes"]) for r in rows])
    check("دقايق الأسبوع ده ٥٠", rows[0]["minutes"] == 50, rows[0])
    check("دقايق الأسبوع اللي فات ٤٥", rows[1]["minutes"] == 45, rows[1])

    text = plus.consistency_text()
    check("النص فيه أيام الأسبوع", ("%d/7" % rows[0]["days"]) in text, text)
    check("النص فيه بار", "█" in text, text)
    check("النص فيه مقارنة", "أحسن" in text or "أقل" in text or "ثابت" in text, text)
    check("النص فيه المتوسط", "متوسطك" in text, text)

    # ---------- الأوامر
    res = plus.handle_command("/goals")
    check("الأمر /goals شغال", res is not None and res[0] and "أهدافك" in res[0],
          (res or [None])[0])
    res = plus.handle_command("/consistency")
    check("الأمر /consistency شغال", res is not None and res[0] and "انتظامك" in res[0],
          (res or [None])[0])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الأهداف والانتظام ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
