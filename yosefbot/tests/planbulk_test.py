#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /planbulk (إضافة ملفات للخطة بالجملة) + /notedump (ملاحظات بالجملة)."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-bulk-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}, {"t": "الصلاة"}, {"t": "الزكاة"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}]},
    ])
    t = plus.now_local().date()

    # ---------- ١) مدخلات غلط
    ok, msg, _a = plus.plan_bulk_add("xxx", "الوضوء", plus.load())
    check("مادة غلط مرفوضة", not ok, msg)
    ok2, msg2, _b = plus.plan_bulk_add("fiqh", "", plus.load())
    check("من غير ملفات مرفوض", not ok2, msg2)

    # ---------- ٢) إضافة ملفين
    ok3, msg3, added = plus.plan_bulk_add("fiqh", "الوضوء, الصلاة", plus.load())
    check("اتضافوا", ok3 and len(added) == 2, added)
    st = plus.load()
    k1 = plus.key("fiqh", "الوضوء")
    k2 = plus.key("fiqh", "الصلاة")
    check("الوضوء النهارده", st["plan_assigned"].get(k1) == t.isoformat(), st["plan_assigned"])
    check("الصلاة بكرة", st["plan_assigned"].get(k2) == (t + dt.timedelta(days=1)).isoformat(),
          st["plan_assigned"])
    check("سجل الخطة اتحدث", bool(st.get("plan_log")), st.get("plan_log"))

    # ---------- ٣) ملف مش موجود + ملف خلص
    st = plus.load()
    st["items"] = {plus.key("fiqh", "الزكاة"): {"done": t.isoformat()}}
    plus.save(st)
    ok4, msg4, added4 = plus.plan_bulk_add("fiqh", "الزكاة, ملف_وهمي", plus.load())
    check("مفيش إضافة", not ok4, msg4)
    check("الرسالة فيها اللي مش لاقيه", "مش لاقي" in msg4 or "مفيش ملف" in msg4, msg4)

    # ---------- ٤) مطابقة تقريبية
    ok5, _m5, added5 = plus.plan_bulk_add("fiqh", "الصلا", plus.load())
    check("المطابقة التقريبية", ok5 and added5 == ["الصلاة"], added5)

    # ---------- ٥) ملاحظات بالجملة
    ok6, msg6 = plus.notes_bulk_add("fiqh", "أول ملاحظة | تاني ملاحظة | تالتة", plus.load())
    check("٣ ملاحظات", ok6, msg6)
    st = plus.load()
    body = st["notes"].get("fiqh::*", "")
    check("الملاحظات محفوظة", "أول ملاحظة" in body and "تالتة" in body, body)
    check("٣ سطور", len([x for x in body.split("\n") if x.strip()]) == 3, body)
    check("فيها التاريخ", "[" in body, body)

    ok7, _ = plus.notes_bulk_add("fiqh", "رابعة", plus.load())
    st = plus.load()
    check("بتتضاف على القديم", len([x for x in st["notes"]["fiqh::*"].split("\n")
                                    if x.strip()]) == 4, st["notes"]["fiqh::*"])

    bad, _ = plus.notes_bulk_add("xxx", "نص", plus.load())
    check("مادة غلط للملاحظات", not bad)
    bad2, _ = plus.notes_bulk_add("fiqh", "  ", plus.load())
    check("نص فاضي مرفوض", not bad2)

    # ---------- ٦) الأوامر شغالة
    res = plus.handle_command("/planbulk fiqh المعادلات")
    check("أمر الخطة شغال", bool(res and res[0]), res)
    res2 = plus.handle_command("/notedump alg ملاحظة أ | ملاحظة ب")
    check("أمر الملاحظات شغال", bool(res2 and res2[0]), res2)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات الخطة والملاحظات بالجملة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
