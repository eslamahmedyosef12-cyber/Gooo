#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /confimport (ثقة دفعة) + /examfeelimport (إحساس دفعة) — يوسف بوت."""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-cfi-")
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

    # ---------- ١) ثقة دفعة واحدة
    ok, msg = plus.conf_import("", plus.load())
    check("نص فاضي مرفوض", ok is False, msg)
    ok, msg = plus.conf_import("fiqh", plus.load())
    check("من غير رقم مرفوض", ok is False, msg)
    check("الرسالة فيها الشكل", "fiqh 4" in msg, msg)

    ok, msg = plus.conf_import("fiqh 4 | alg 3", plus.load())
    check("مادتين اتسجلوا", ok is True and "<b>2</b>" in msg, msg)
    st = plus.load()
    check("ثقة الفقه ٤", int(st["conf"]["fiqh"]) == 4, st["conf"])
    check("ثقة الجبر ٣", int(st["conf"]["alg"]) == 3, st["conf"])
    check("السجل فيه ٢", len(st["conf_hist"]) == 2, st["conf_hist"])

    ok, msg = plus.conf_import("fiqh 9 | alg 2", plus.load())
    check("رقم غلط بيتخطى", ok is True and "<b>1</b>" in msg, msg)
    check("الفقه لسه ٤", int(plus.load()["conf"]["fiqh"]) == 4, plus.load()["conf"])
    check("الجبر بقى ٢", int(plus.load()["conf"]["alg"]) == 2, plus.load()["conf"])

    ok, msg = plus.conf_import("xxx 3", plus.load())
    check("مادة غلط مرفوضة", ok is False, msg)

    # ---------- ٢) إحساس دفعة واحدة
    ok, msg = plus.exam_feel_import("", plus.load())
    check("نص فاضي مرفوض", ok is False, msg)
    ok, msg = plus.exam_feel_import("fiqh", plus.load())
    check("من غير إحساس مرفوض", ok is False, msg)
    check("الرسالة فيها الخيارات", "سهل" in msg, msg)

    ok, msg = plus.exam_feel_import("fiqh easy | alg صعب", plus.load())
    check("إحساس مادتين اتسجل", ok is True and "<b>2</b>" in msg, msg)
    st = plus.load()
    check("الفقه سهل", st["exam_feel"]["fiqh"]["f"] == "easy", st["exam_feel"])
    check("الجبر صعب", st["exam_feel"]["alg"]["f"] == "hard", st["exam_feel"])

    ok, msg = plus.exam_feel_import("fiqh غريب | alg متوسط", plus.load())
    check("إحساس غلط بيتخطى", ok is True and "<b>1</b>" in msg, msg)
    check("الجبر بقى متوسط", plus.load()["exam_feel"]["alg"]["f"] == "ok",
          plus.load()["exam_feel"])
    check("الفقه لسه سهل", plus.load()["exam_feel"]["fiqh"]["f"] == "easy",
          plus.load()["exam_feel"])

    ok, msg = plus.exam_feel_import("xxx easy", plus.load())
    check("مادة غلط مرفوضة", ok is False, msg)

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
