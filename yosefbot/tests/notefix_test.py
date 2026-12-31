#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /notefix (تعديل ملاحظة) + /planunpin (فك تثبيت ملف)."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-nf-")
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
    t = plus.now_local().date()

    # ---------- ١) ملاحظات وتعديلها
    bad, _ = plus.note_fix("fiqh", 1, "نص", plus.load())
    check("مفيش ملاحظات", not bad)
    bad2, _ = plus.note_fix("xxx", 1, "نص", plus.load())
    check("مادة غلط", not bad2)

    plus.notes_bulk_add("fiqh", "ملاحظة أولى | ملاحظة تانية", plus.load())
    ok, msg = plus.note_fix("fiqh", 2, "ملاحظة معدّلة", plus.load())
    check("التعديل اشتغل", ok, msg)
    st = plus.load()
    body = st["notes"]["fiqh::*"]
    check("النص القديم اتشال", "ملاحظة تانية" not in body, body)
    check("النص الجديد موجود", "ملاحظة معدّلة" in body, body)
    check("الأولى زي ما هي", "ملاحظة أولى" in body, body)
    check("الترتيب محفوظ", body.split("\n")[1].endswith("ملاحظة معدّلة"), body)
    check("التاريخ محفوظ", body.split("\n")[1].startswith("["), body)

    bad3, msg3 = plus.note_fix("fiqh", 9, "نص", plus.load())
    check("رقم بره المدى مرفوض", not bad3, msg3)
    bad4, _ = plus.note_fix("fiqh", "x", "نص", plus.load())
    check("رقم غلط مرفوض", not bad4)
    bad5, _ = plus.note_fix("fiqh", 1, "   ", plus.load())
    check("نص فاضي مرفوض", not bad5)

    # ---------- ٢) فك تثبيت
    bad6, _ = plus.plan_unpin("fiqh::الوضوء", plus.load())
    check("مفيش مثبت", not bad6)

    st = plus.load()
    st["plan_pin"] = {plus.key("fiqh", "الوضوء"): 1, plus.key("alg", "المعادلات"): 1}
    st["plan_assigned"] = {plus.key("fiqh", "الوضوء"): t.isoformat()}
    plus.save(st)

    ok7, msg7 = plus.plan_unpin("fiqh::الوضوء", plus.load())
    check("اتفك التثبيت", ok7, msg7)
    st = plus.load()
    check("الوضوء اتشال من المثبت", plus.key("fiqh", "الوضوء") not in st["plan_pin"],
          st["plan_pin"])
    check("الجبر لسه مثبت", plus.key("alg", "المعادلات") in st["plan_pin"], st["plan_pin"])

    bad8, _ = plus.plan_unpin("alg::ملف_وهمي", plus.load())
    check("ملف مش مثبت مرفوض", not bad8)
    bad9, _ = plus.plan_unpin("", plus.load())
    check("من غير ملف مرفوض", not bad9)

    # ---------- ٣) الأوامر شغالة
    res = plus.handle_command("/notefix fiqh 1 ملاحظة تالتة")
    check("أمر التعديل شغال", bool(res and res[0]), res)
    res2 = plus.handle_command("/planunpin alg::المعادلات")
    check("أمر فك التثبيت شغال", bool(res2 and res2[0]), res2)
    check("المثبت فضى", plus.load()["plan_pin"] == {}, plus.load()["plan_pin"])

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات تعديل الملاحظات وفك التثبيت ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
