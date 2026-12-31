#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /missdel + /distractdel + /doubtedit — يوسف بوت."""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-fix-")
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

    # ---------- ١) مسح غلطة
    ok, msg = plus.miss_del("", plus.load())
    check("مفيش غلطات", ok is False, msg)
    for why in ("غفلة", "نسيان", "وقت"):
        plus.add_miss("fiqh", why, "الوضوء" if why == "غفلة" else "", plus.load())
    ok, msg = plus.miss_del("", plus.load())
    check("القائمة بتتعرض", ok is True, msg)
    check("القائمة فيها ٣", "3)" in msg, msg)
    check("الأحدث الأول (وقت)", "وقت" in msg.split("1)")[1][:60], msg[:400])

    ok, msg = plus.miss_del("1", plus.load())
    check("مسح الأحدث نجح", ok is True, msg)
    st = plus.load()
    check("بقى غلطتين", len(st["misses"]) == 2, st["misses"])
    check("اللي اتمسح هو «وقت»", not any(r["why"] == "وقت" for r in st["misses"]),
          st["misses"])
    ok, msg = plus.miss_del("9", plus.load())
    check("رقم كبير مرفوض", ok is False, msg)
    ok, msg = plus.miss_del("x", plus.load())
    check("رقم مش رقم مرفوض", ok is False, msg)

    # ---------- ٢) مسح مشتت
    ok, msg = plus.distraction_del("", plus.load())
    check("مفيش مشتتات", ok is False, msg)
    plus.add_distraction("الموبايل", 10, plus.load())
    plus.add_distraction("الشلة", 25, plus.load())
    ok, msg = plus.distraction_del("", plus.load())
    check("قائمة المشتتات", ok is True and "الشلة" in msg, msg)
    ok, msg = plus.distraction_del("1", plus.load())
    check("مسح المشتت نجح", ok is True, msg)
    st = plus.load()
    check("بقى مشتت واحد", len(st["distractions"]) == 1, st["distractions"])
    check("اللي اتمسح هو «الشلة»", st["distractions"][0]["w"] == "الموبايل",
          st["distractions"])
    check("الرسالة فيها الدقايق", "25" in msg, msg)

    # ---------- ٣) تعديل سؤال
    plus.doubt_add("fiqh", "إزاي أحسب نصيب الأم؟", plus.load())
    plus.doubt_add("alg", "إيه الفرق بين الدالة والمعادلة؟", plus.load())
    ok, msg = plus.doubt_edit("1", "إزاي أحسب نصيب الأم والزوجة؟", plus.load())
    check("التعديل نجح", ok is True, msg)
    st = plus.load()
    check("السؤال الأول اتعدّل",
          st["doubts"][0]["q"] == "إزاي أحسب نصيب الأم والزوجة؟", st["doubts"][0])
    check("السؤال التاني ما اتلمسش", st["doubts"][1]["q"].startswith("إيه الفرق"),
          st["doubts"][1])
    check("الرسالة فيها القديم والجديد", "من:" in msg and "لـ:" in msg, msg)

    ok, msg = plus.doubt_edit("9", "نص", plus.load())
    check("رقم كبير مرفوض", ok is False, msg)
    ok, msg = plus.doubt_edit("1", "", plus.load())
    check("نص فاضي مرفوض", ok is False, msg)

    # ---------- ٤) سؤال مقفول مش بيتعدل
    plus.doubt_done("2", plus.load())
    ok, msg = plus.doubt_edit("2", "نص جديد", plus.load())
    check("المفتوح بس بيتعدل", ok is False, msg)
    check("المقفول ما اتغيرش",
          plus.load()["doubts"][1]["q"].startswith("إيه الفرق"), plus.load()["doubts"][1])

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
