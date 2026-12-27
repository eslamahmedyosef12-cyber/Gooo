#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: امتحانات متزاحمة /examclash + عدّات الهدف /gradehit (البوت الخاص).

    python yosefbot/tests/examclash_gradehit_test.py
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


def day(offset):
    return (dt.date.fromisoformat(plus.today()) + dt.timedelta(days=offset)).isoformat()


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}]},
        {"k": "eng", "n": "الإنجليزي", "items": [{"t": "Unit 1"}]},
    ])

    # ---------- فاضي
    st = plus.load()
    check("مفيش امتحانات", "مفيش امتحانات" in plus.exam_clash_text(st),
          plus.exam_clash_text(st)[:150])
    check("مفيش أهداف", "مفيش أهداف" in plus.grade_hit_text(st), plus.grade_hit_text(st)[:150])

    # ---------- امتحانات
    st = plus.load()
    st["exams"] = {"fiqh": day(10), "alg": day(10), "eng": day(20)}
    plus.save(st)

    items, pairs = plus.exam_clash_rows()
    check("٣ امتحانات", len(items) == 3, items)
    check("زوج متزاحم واحد", len(pairs) == 1 and pairs[0]["gap"] == 0, pairs)

    txt = plus.exam_clash_text()
    check("عنوان التزاحم", "امتحانات متزاحمة" in txt, txt[:200])
    check("فيه نفس اليوم", "في نفس اليوم" in txt, txt[:400])
    check("فيه المادتين", "الفقه" in txt and "الجبر" in txt, txt[:400])

    # امتحانات متباعدة
    st = plus.load()
    st["exams"] = {"fiqh": day(10), "alg": day(25)}
    plus.save(st)
    txt2 = plus.exam_clash_text()
    check("مفيش تزاحم", "مفيش امتحانات في نفس اليوم" in txt2, txt2[:300])

    # بينهم يوم واحد
    st = plus.load()
    st["exams"] = {"fiqh": day(10), "alg": day(11)}
    plus.save(st)
    _i, pairs2 = plus.exam_clash_rows()
    check("بينهم يوم", len(pairs2) == 1 and pairs2[0]["gap"] == 1, pairs2)
    check("نص البيان", "بينهم 1 يوم" in plus.exam_clash_text(), plus.exam_clash_text()[:400])

    # ---------- عدّات الهدف
    st = plus.load()
    st["targets"] = {"fiqh": 90, "alg": 60}
    st["grades"] = {
        "fiqh": [
            {"s": 18, "m": 20, "w": 0, "t": "", "d": day(-5)},
            {"s": 15, "m": 20, "w": 0, "t": "", "d": day(-3)},
            {"s": 19, "m": 20, "w": 0, "t": "", "d": day(-1)},
        ],
        "alg": [
            {"s": 13, "m": 20, "w": 0, "t": "", "d": day(-4)},
            {"s": 12, "m": 20, "w": 0, "t": "", "d": day(-2)},
        ],
    }
    plus.save(st)

    rows = plus.grade_hit_rows()
    by = {r["sid"]: r for r in rows}
    check("مادتين بأهداف", set(by) == {"fiqh", "alg"}, list(by))
    check("الفقه 2 من 3", by["fiqh"]["hit"] == 2 and by["fiqh"]["n"] == 3, by["fiqh"])
    check("نسبة الفقه", by["fiqh"]["pct"] == 67, by["fiqh"])
    check("الجبر 2 من 2", by["alg"]["hit"] == 2 and by["alg"]["pct"] == 100, by["alg"])
    check("الأضعف الأول", rows[0]["sid"] == "fiqh", [r["sid"] for r in rows])

    gtxt = plus.grade_hit_text()
    check("عنوان العدّات", "كم مرة وصلت لهدفك" in gtxt, gtxt[:200])
    check("فيه الفقه", "الفقه" in gtxt and "2 من 3" in gtxt, gtxt[:400])

    # هدف عالي
    st = plus.load()
    st["targets"] = {"fiqh": 100}
    plus.save(st)
    high = plus.grade_hit_text()
    check("هدف عالي", "بعيدة عن هدفك" in high or "0 من 3" in high, high[:400])

    # ---------- من الأوامر
    out = plus.handle_command("/examclash")
    check("أمر examclash", out and "امتحانات متزاحمة" in out[0], (out or [None])[0])
    out = plus.handle_command("/امتحانات_متزاحمة")
    check("العربي تزاحم", out and "امتحانات متزاحمة" in out[0], (out or [None])[0])
    out = plus.handle_command("/gradehit")
    check("أمر gradehit", out and "كم مرة وصلت لهدفك" in out[0], (out or [None])[0])
    out = plus.handle_command("/عدّات_هدفي")
    check("العربي عدّات", out and "كم مرة وصلت لهدفك" in out[0], (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه examclash", "/examclash" in h, "")
    check("الدليل فيه gradehit", "/gradehit" in h, "")
    check("مفيش تكرار", h.count("/examclash") == 1 and h.count("/gradehit") == 1, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الامتحانات المتزاحمة وعدّات الهدف ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
