#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /sleepplan (خطة النوم قبل الامتحان) + /feelvsresult (إحساسك مقابل نتيجتك)."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-sp-")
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

    # ---------- ١) مفيش امتحانات
    rows = plus.sleep_plan_rows(plus.load())
    check("مفيش امتحانات", rows == [], rows)
    txt = plus.sleep_plan_text(plus.load())
    check("نص فاضي", "/exam fiqh" in txt, txt[:250])

    # ---------- ٢) امتحان بعد ٣ أيام الساعة ٩
    st = plus.load()
    st["exams"] = {"fiqh": (t + dt.timedelta(days=3)).isoformat()}
    st["exam_info"] = {"fiqh": {"time": "09:00", "place": "قاعة ٣"}}
    st["sleep_goal"] = 7.0
    plus.save(st)

    rows = plus.sleep_plan_rows(plus.load())
    check("امتحان واحد", len(rows) == 1, rows)
    r = rows[0]
    check("فاضل ٣ أيام", r["left"] == 3, r)
    check("الامتحان ٠٩:٠٠", r["start"] == "09:00", r)
    check("تصحى ٠٧:٠٠", r["wake"] == "07:00", r)
    check("تنام ٢٤:٠٠", r["bed"] == "00:00", r)
    check("هدف ٧ ساعات", r["goal"] == 7.0, r)

    txt = plus.sleep_plan_text(plus.load())
    check("النص فيه الفقه", "الفقه" in txt, txt[:300])
    check("النص فيه تنام", "تنام" in txt, txt[:400])

    # ---------- ٣) امتحان بعيد (٣٠ يوم) مستبعد
    st = plus.load()
    st["exams"] = {"fiqh": (t + dt.timedelta(days=30)).isoformat()}
    plus.save(st)
    check("البعيد مستبعد", plus.sleep_plan_rows(plus.load()) == [], plus.sleep_plan_rows(plus.load()))

    # ---------- ٤) إحساسك مقابل نتيجتك
    txt = plus.feel_vs_result_text(plus.load())
    check("نص فاضي للإحساس", "/examfeel" in txt, txt[:250])

    st = plus.load()
    st["exam_feel"] = {"fiqh": {"f": "hard", "d": t.isoformat()},
                       "alg": {"f": "easy", "d": t.isoformat()}}
    st["exam_results"] = {
        "fiqh": [{"d": t.isoformat(), "s": 16, "m": 20}],
        "alg": [{"d": t.isoformat(), "s": 12, "m": 20}],
    }
    plus.save(st)

    rows = plus.feel_vs_result_rows(plus.load())
    check("مادتين", len(rows) == 2, rows)
    fiqh = [r for r in rows if r["sid"] == "fiqh"][0]
    check("الفقه صعب ٨٠٪", fiqh["feel"] == "hard" and fiqh["avg"] == 80.0, fiqh)
    alg = [r for r in rows if r["sid"] == "alg"][0]
    check("الجبر سهل ٦٠٪", alg["feel"] == "easy" and alg["avg"] == 60.0, alg)

    txt = plus.feel_vs_result_text(plus.load())
    check("النص فيه صعب", "صعب" in txt, txt[:400])
    check("النص فيه إحساسك مش دقيق", "إحساسك مش دقيق" in txt, txt[:700])

    # ---------- ٥) الأوامر شغالة
    res = plus.handle_command("/sleepplan")
    check("أمر النوم شغال", bool(res and res[0]), res)
    res2 = plus.handle_command("/feelvsresult")
    check("أمر الإحساس شغال", bool(res2 and res2[0]), res2)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات خطة النوم والإحساس مقابل النتيجة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
