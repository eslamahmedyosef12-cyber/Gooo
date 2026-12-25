#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: مواد الخطر /risksubjects + نومك أسبوع بأسبوع /sleeptrend (البوت الخاص).

    python yosefbot/tests/risksubjects_sleeptrend_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-rs-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس %d" % i} for i in range(1, 5)]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس %d" % i} for i in range(1, 3)]},
    ])
    st = plus.load()
    td = plus.now_local().date()
    iso = lambda i: (td + dt.timedelta(days=i)).isoformat()  # noqa: E731

    # ---------- مواد الخطر
    txt = plus.risk_subjects_text(st)
    check("مواد فاضية = مفيش ضغط", "مفيش ضغط" in txt or "تستحق وقتك" in txt, txt[:250])

    st["items"] = {
        "fiqh::درس 1": {"done": iso(-2)},
        "alg::درس 1": {"done": iso(-1)},
    }
    st["misses"] = [
        {"d": iso(-1), "sid": "fiqh", "why": "غفلة"},
        {"d": iso(-2), "sid": "fiqh", "why": "نسيان"},
        {"d": iso(-3), "sid": "fiqh", "why": "مش فاهم"},
        {"d": iso(-1), "sid": "alg", "why": "غفلة"},
    ]
    st["targets"] = {"fiqh": 90}
    st["exam_results"] = {"fiqh": [{"d": iso(-5), "s": 60, "m": 100}]}
    st["exams"] = {"fiqh": iso(4), "alg": iso(40)}
    plus.save(st)
    st = plus.load()

    rows = plus.subject_risk(st)
    top = rows[0]
    check("الفقه في المقدمة", top["sid"] == "fiqh", top)
    check("الفقه: ٣ ملفات مفتوحة", top["opened"] == 3, top["opened"])
    check("الفقه: ٣ غلطات", top["misses"] == 3, top["misses"])
    check("الفقه: متوسط ٦٠", abs(top["avg"] - 60.0) < 1e-9, top["avg"])
    check("الفقه: الامتحان بعد ٤ أيام", top["days"] == 4, top["days"])
    check("الفقه أعلى خطر من الجبر", top["score"] > rows[1]["score"],
          (top["score"], rows[1]["score"]))

    txt = plus.risk_subjects_text(st)
    check("النص فيه الفقه", "الفقه" in txt, txt[:400])
    check("النص فيه عدد الغلطات", "غلطة" in txt, txt[:500])
    check("النص فيه الامتحان القريب", "امتحان بعد 4 يوم" in txt, txt[:600])
    check("النص فيه ابدأ بـ", "ابدأ بـ" in txt, txt[:700])

    # ---------- نومك أسبوع بأسبوع
    check("من غير نوم", "مفيش نوم مسجل" in plus.sleep_trend_text(4, st),
          plus.sleep_trend_text(4, st)[:200])

    st["sleep"] = {}
    for i in range(1, 15):
        st["sleep"][iso(-i)] = 6.0 if i <= 7 else 7.5
    plus.save(st)
    st = plus.load()

    rows = plus.sleep_trend(4, st)
    check("٤ أسابيع", len(rows) == 4, len(rows))
    check("الأسبوع الحالي ٦ ليالي", rows[0]["days"] == 6, rows[0])
    check("متوسط الأسبوع الحالي ٦", abs(rows[0]["avg"] - 6.0) < 1e-9, rows[0])
    check("الأسبوع اللي فات ٧.٣", abs(rows[1]["avg"] - (51 / 7.0)) < 1e-9, rows[1])

    txt = plus.sleep_trend_text(4, st)
    check("النص فيه الأسابيع", "أسبوع" in txt, txt[:300])
    check("النص فيه الهبوط", "قلّ" in txt, txt[:600])

    st["sleep_goal"] = 7
    plus.save(st)
    st = plus.load()
    txt = plus.sleep_trend_text(4, st)
    check("النص بيقارن بالهدف", "الهدف" in txt, txt[:500])
    check("النص فيه تحت الهدف", "تحت" in txt, txt[:500])

    # ---------- كل الأوامر الجديدة موصولة (بتمنع تمرير st في مكان الأيام)
    plus.save(st)
    for cmd in ("/topicplan", "/turnover", "/distracttime", "/sleepgoal",
                "/planpace", "/risksubjects", "/sleeptrend", "/examtopics",
                "/mb", "/reviewload", "/sleep", "/topics"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, bool(res) and bool(res[0]), (res or [""])[0][:80])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات مواد الخطر والنوم الأسبوعي ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
