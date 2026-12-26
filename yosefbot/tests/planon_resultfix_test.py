#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: خطة يوم معيّن /planon + تصحيح نتيجة امتحان /resultfix (البوت الخاص).

    python yosefbot/tests/planon_resultfix_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-pr-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}, {"t": "الصلاة"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}]},
    ])
    today = plus.now_local().date()
    iso = lambda i: (today + dt.timedelta(days=i)).isoformat()  # noqa: E731

    # ---------- planon
    d = plus.plan_on("", st=plus.load())
    check("يوم فاضي", d is not None and d["rows"] == [], d)
    check("نص يوم فاضي", "مفيش حاجة متخططة" in plus.plan_on_text("", st=plus.load()),
          plus.plan_on_text("", st=plus.load())[:200])
    check("تاريخ غلط", plus.plan_on("32/13/2026", st=plus.load()) is None, "should be None")
    check("نص تاريخ غلط", "/planon" in plus.plan_on_text("x", st=plus.load()),
          plus.plan_on_text("x", st=plus.load())[:120])

    plus.plan_move("fiqh::الوضوء", iso(0), st=plus.load())
    plus.plan_move("alg::المعادلات", iso(1), st=plus.load())
    d = plus.plan_on("today", st=plus.load())
    check("ملف واحد النهارده", len(d["rows"]) == 1 and d["rows"][0]["title"] == "الوضوء", d)
    check("الوقت متوقع", d["minutes"] > 0, d["minutes"])
    check("فاضل واحد", d["left"] == 1, d["left"])

    d = plus.plan_on("بكرة", st=plus.load())
    check("بكرة فيه الجبر", len(d["rows"]) == 1 and d["rows"][0]["name"] == "الجبر", d)

    txt = plus.plan_on_text("today", st=plus.load())
    check("النص فيه الملف", "الوضوء" in txt, txt[:300])
    check("النص فيه فاضل", "فاضل" in txt, txt[:300])

    plus.mark("fiqh", "الوضوء")
    d = plus.plan_on("today", st=plus.load())
    check("خلص مايتحسبش وقت", d["minutes"] == 0, d["minutes"])
    check("خلص لسه في الخطة", d["rows"][0]["done"] is True, d["rows"])
    txt = plus.plan_on_text("today", st=plus.load())
    check("النص بيقول خلص", "خلص ✅" in txt, txt[:300])

    # ---------- resultfix
    plus.add_exam_result("fiqh", "18", "20", st=plus.load())
    plus.add_exam_result("fiqh", "15", "20", st=plus.load())
    plus.add_exam_result("alg", "9", "10", st=plus.load())

    ok, msg = plus.fix_exam_result("xyz", "1", "10/20", st=plus.load())
    check("مادة مش موجودة", ok is False and "مش موجودة" in msg, msg)
    ok, msg = plus.fix_exam_result("fiqh", "9", "10/20", st=plus.load())
    check("رقم غلط", ok is False and "مفيش نتيجة رقم 9" in msg, msg)
    ok, msg = plus.fix_exam_result("fiqh", "1", "abc", st=plus.load())
    check("درجة مش بصيغة", ok is False and "resultfix" in msg, msg)
    ok, msg = plus.fix_exam_result("fiqh", "1", "25/20", st=plus.load())
    check("أكبر من المجموع", ok is False and "المجموع" in msg, msg)

    ok, msg = plus.fix_exam_result("fiqh", "2", "17/20", st=plus.load())
    st = plus.load()
    rows = st["exam_results"]["fiqh"]
    check("التصحيح نجح", ok is True, msg)
    check("النتيجة اتصلحت", float(rows[1]["s"]) == 17.0, rows[1])
    check("الأولى ما اتلمستش", float(rows[0]["s"]) == 18.0, rows[0])
    check("العدد ما اتغيرش", len(rows) == 2, rows)
    check("الرسالة فيها القديم والجديد", "15/20" in msg and "17/20" in msg, msg)
    check("الجبر متأثرش", float(st["exam_results"]["alg"][0]["s"]) == 9.0,
          st["exam_results"]["alg"])

    # ---------- الأوامر موصولة
    res = plus.handle_command("/planon بكرة")
    check("أمر /planon شغال", bool(res) and bool(res[0]), (res or [""])[0][:80])
    res = plus.handle_command("/resultfix fiqh 1 19/20")
    check("أمر /resultfix شغال", bool(res) and bool(res[0]), (res or [""])[0][:80])
    res = plus.handle_command("/resultfix")
    check("أمر /resultfix من غير وسائط", bool(res) and "/resultfix" in res[0],
          (res or [""])[0][:120])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات خطة اليوم وتصحيح النتيجة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
