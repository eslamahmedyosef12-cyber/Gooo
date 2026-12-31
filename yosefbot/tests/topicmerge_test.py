#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /topicmerge (دمج موضوعين) + /sleepdel (مسح تسجيل نوم)."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-tm-")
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
    ds = t.isoformat()

    # ---------- ١) مدخلات غلط
    bad, _ = plus.topic_merge("fiqh", "الوضوء", "الطهارة", plus.load())
    check("مفيش مواضيع", not bad)
    plus.topics_bulk_add("fiqh", "الوضوء 2", plus.load())
    bad2, _ = plus.topic_merge("fiqh", "الوضوء", "الطهارة", plus.load())
    check("موضوع واحد بس", not bad2)
    plus.topics_bulk_add("fiqh", "الطهارة 4, الصلاة 5", plus.load())
    bad3, _ = plus.topic_merge("xxx", "الوضوء", "الطهارة", plus.load())
    check("مادة غلط", not bad3)
    bad4, _ = plus.topic_merge("fiqh", "", "الطهارة", plus.load())
    check("من غير اسم", not bad4)
    bad5, _ = plus.topic_merge("fiqh", "الوضوء", "الوضوء", plus.load())
    check("نفس الموضوع", not bad5)
    bad6, _ = plus.topic_merge("fiqh", "مش موجود", "الطهارة", plus.load())
    check("موضوع مش موجود", not bad6)

    # ---------- ٢) الدمج
    ok, msg = plus.topic_merge("fiqh", "الوضوء", "الطهارة", plus.load())
    check("اتدموا", ok, msg)
    st = plus.load()
    topics = st["topics"]["fiqh"]
    check("بقى ٢ مواضيع", len(topics) == 2, topics)
    check("الطهارة موجودة بثقة ٤", topics.get("الطهارة", {}).get("c") == 4, topics)
    check("الوضوء اتشال", "الوضوء" not in topics, topics)

    # ---------- ٣) دمج بمطابقة تقريبية
    ok2, _ = plus.topic_merge("fiqh", "الطها", "الصلاة")
    check("المطابقة التقريبية", ok2)
    st = plus.load()
    check("بقى موضوع واحد", len(st["topics"]["fiqh"]) == 1, st["topics"]["fiqh"])
    check("الثقة الأعلى ٥", list(st["topics"]["fiqh"].values())[0]["c"] == 5,
          st["topics"]["fiqh"])

    # ---------- ٤) مسح النوم
    bad7, _ = plus.sleep_del("", plus.load())
    check("مفيش نوم", not bad7)
    st = plus.load()
    st["sleep"] = {ds: 8.0, (t - dt.timedelta(days=1)).isoformat(): 6.0}
    plus.save(st)

    ok8, msg8 = plus.sleep_del("", plus.load())
    check("نوم النهارده اتمسح", ok8, msg8)
    st = plus.load()
    check("النهارده اتشال", ds not in st["sleep"], st["sleep"])
    check("امبارح لسه", (t - dt.timedelta(days=1)).isoformat() in st["sleep"], st["sleep"])
    ok9, _ = plus.sleep_del((t - dt.timedelta(days=1)).isoformat(), plus.load())
    check("مسح يوم محدد", ok9)
    bad10, _ = plus.sleep_del("مش تاريخ", plus.load())
    check("تاريخ غلط مرفوض", not bad10)

    # ---------- ٥) الأوامر شغالة
    plus.topics_bulk_add("alg", "المعادلات 2, الدوال 3", plus.load())
    res = plus.handle_command("/topicmerge alg المعادلات الدوال")
    check("أمر الدمج شغال", bool(res and res[0]), res)
    res2 = plus.handle_command("/sleepdel")
    check("أمر مسح النوم شغال", bool(res2 and res2[0]), res2)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات دمج المواضيع ومسح النوم ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
