#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /gradewhy (سبب الدرجة) + /sleepwhy (سبب النوم) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-gsw-")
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

    # ---------- ١) أسباب الدرجات
    txt = plus.grade_why_text(None, plus.load())
    check("مفيش أسباب", "مفيش أسباب" in txt, txt[:200])
    ok, msg = plus.grade_why_add("xxx", "سبب", plus.load())
    check("مادة غلط مرفوضة", ok is False, msg)
    ok, msg = plus.grade_why_add("fiqh", "", plus.load())
    check("نص فاضي مرفوض", ok is False, msg)

    ok, msg = plus.grade_why_add("fiqh", "مش فاهم الوحدة", plus.load())
    check("السبب اتسجل", ok is True, msg)
    check("الرسالة فيها السبب", "مش فاهم الوحدة" in msg, msg)
    st = plus.load()
    check("محفوظ في المادة", len(st["grade_why"]["fiqh"]) == 1, st["grade_why"])

    ok, msg = plus.grade_why_add("alg", "مفيش وقت كفاية", plus.load())
    check("مادة تانية اتسجلت", ok is True, msg)
    st = plus.load()
    check("مادتين في الأسباب", len(st["grade_why"]) == 2, st["grade_why"])

    txt = plus.grade_why_text(None, plus.load())
    check("النص فيه الفقه", "الفقه" in txt, txt[:400])
    check("النص فيه الجبر", "الجبر" in txt, txt[:600])
    check("النص فيه السبب", "مش فاهم الوحدة" in txt, txt[:400])

    txt = plus.grade_why_text("fiqh", plus.load())
    check("لمادة واحدة: الفقه بس", "الفقه" in txt and "الجبر" not in txt, txt[:400])

    # ---------- ٢) أسباب النوم
    txt = plus.sleep_why_text(plus.load())
    check("مفيش أسباب نوم", "مفيش أسباب" in txt, txt[:200])
    ok, msg = plus.sleep_why_add("", plus.load())
    check("نص فاضي مرفوض", ok is False, msg)

    ok, msg = plus.sleep_why_add("سهرت على مادة", plus.load())
    check("سبب النوم اتسجل", ok is True, msg)
    y = (t - dt.timedelta(days=1)).isoformat()
    st = plus.load()
    check("محفوظ على امبارح", st["sleep_why"].get(y) == "سهرت على مادة", st["sleep_why"])

    ok, msg = plus.sleep_why_add("قهوة كتير", plus.load(), day=(t - dt.timedelta(days=2)).isoformat())
    check("بتاريخ محدد", ok is True, msg)
    st = plus.load()
    check("التاريخ التاني محفوظ",
          st["sleep_why"].get((t - dt.timedelta(days=2)).isoformat()) == "قهوة كتير",
          st["sleep_why"])

    future = (t + dt.timedelta(days=1)).isoformat()
    ok, msg = plus.sleep_why_add("حاجة", plus.load(), day=future)
    check("تاريخ جاي مرفوض", ok is False, msg)
    ok, msg = plus.sleep_why_add("حاجة", plus.load(), day="كلام")
    check("تاريخ غلط مرفوض", ok is False, msg)

    txt = plus.sleep_why_text(plus.load())
    check("النص فيه السببين", "سهرت على مادة" in txt and "قهوة كتير" in txt, txt[:500])
    check("مرتب بالأحدث", txt.index("سهرت على مادة") < txt.index("قهوة كتير"), txt[:500])

    # ---------- ٣) الربط بساعات النوم
    plus.add_sleep(6.5, plus.load(), day=y)
    ok, msg = plus.sleep_why_add("سهرت على مادة تاني", plus.load())
    check("الربط بالساعات", "6.5" in msg, msg)

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
