#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /topicdel (مسح موضوع) + /mooddel (مسح تسجيل طاقة)."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-td-")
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

    # ---------- ١) مفيش مواضيع
    bad, _ = plus.topic_del("fiqh", "الوضوء", plus.load())
    check("مفيش مواضيع", not bad)
    bad2, _ = plus.topic_del("xxx", "الوضوء", plus.load())
    check("مادة غلط", not bad2)

    # ---------- ٢) مسح موضوع
    plus.topics_bulk_add("fiqh", "الوضوء 3, الصلاة 2", plus.load())
    ok, msg = plus.topic_del("fiqh", "الوضوء", plus.load())
    check("اتمسح", ok, msg)
    st = plus.load()
    check("الوضوء اتشال", "الوضوء" not in st["topics"]["fiqh"], st["topics"]["fiqh"])
    check("الصلاة لسه", "الصلاة" in st["topics"]["fiqh"], st["topics"]["fiqh"])

    # ---------- ٣) مطابقة تقريبية + مسح آخر موضوع
    ok2, _ = plus.topic_del("fiqh", "الصلا", plus.load())
    check("المطابقة التقريبية", ok2)
    st = plus.load()
    check("المادة اتشالت من الخريطة", "fiqh" not in (st.get("topics") or {}), st.get("topics"))

    bad3, _ = plus.topic_del("fiqh", "مش موجود", plus.load())
    check("موضوع غلط مرفوض", not bad3)
    bad4, _ = plus.topic_del("fiqh", "", plus.load())
    check("من غير اسم مرفوض", not bad4)

    # ---------- ٤) مسح الطاقة
    bad5, _ = plus.mood_del("", plus.load())
    check("مفيش طاقة", not bad5)
    st = plus.load()
    st["mood"] = {ds: 4, (t - dt.timedelta(days=1)).isoformat(): 2}
    st["mood_why"] = {ds: "تعبان"}
    plus.save(st)

    ok6, msg6 = plus.mood_del("", plus.load())
    check("طاقة النهارده اتمسحت", ok6, msg6)
    st = plus.load()
    check("النهارده اتشال", ds not in st["mood"], st["mood"])
    check("السبب اتشال", ds not in (st.get("mood_why") or {}), st.get("mood_why"))
    check("امبارح لسه", (t - dt.timedelta(days=1)).isoformat() in st["mood"], st["mood"])

    ok7, _ = plus.mood_del((t - dt.timedelta(days=1)).isoformat(), plus.load())
    check("مسح يوم محدد", ok7)
    bad8, _ = plus.mood_del("مش تاريخ", plus.load())
    check("تاريخ غلط مرفوض", not bad8)

    # ---------- ٥) الأوامر شغالة
    plus.topics_bulk_add("alg", "المعادلات 2", plus.load())
    res = plus.handle_command("/topicdel alg المعادلات")
    check("أمر مسح الموضوع شغال", bool(res and res[0]), res)
    res2 = plus.handle_command("/mooddel")
    check("أمر مسح الطاقة شغال", bool(res2 and res2[0]), res2)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات مسح الموضوع والطاقة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
