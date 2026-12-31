#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /classimport (استيراد الجدول) + /doubtsimport (استيراد أسئلة) — يوسف بوت."""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-import-")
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

    # ---------- ١) استيراد جدول
    ok, msg = plus.class_import("", plus.load())
    check("نص فاضي مرفوض", ok is False, msg)
    check("رسالة فيها مثال", "classimport" in msg, msg)

    ok, msg = plus.class_import("السبت 1 fiqh | الأحد 2 alg | الاثنين 3 fiqh", plus.load())
    check("الاستيراد نجح", ok is True, msg)
    check("الرسالة فيها ٣ اتضاف", "<b>3</b>" in msg, msg)
    st = plus.load()
    check("٣ حصص في الحالة", len(st["timetable"]) == 3, st["timetable"])
    days = sorted(r["d"] for r in st["timetable"])
    check("الأيام صح", days == sorted([5, 6, 0]), days)
    check("المادة اتسجلت", any(r["sid"] == "alg" for r in st["timetable"]), st["timetable"])

    # ---------- ٢) استيراد بيكرر مكان موجود → تغيير
    ok, msg = plus.class_import("السبت 1 alg", plus.load())
    check("التعديل نجح", ok is True, msg)
    check("الرسالة فيها اتغيّر ١", "اتغيّر: <b>1</b>" in msg, msg)
    st = plus.load()
    sat1 = [r for r in st["timetable"] if r["d"] == 5 and r["p"] == 1]
    check("الحصة اتغيّرت للجبر", len(sat1) == 1 and sat1[0]["sid"] == "alg", sat1)
    check("عدد الحصص لسه ٣", len(st["timetable"]) == 3, st["timetable"])

    # ---------- ٣) سطور غلط بتتخطى والباقي بيتسجل
    ok, msg = plus.class_import("الثلاثاء 4 fiqh | سطر غلط | الخميس x alg", plus.load())
    check("الاستيراد الجزئي نجح", ok is True, msg)
    check("الرسالة فيها اللي ما اتقريش", "ما اتقريش" in msg, msg)
    st = plus.load()
    check("اتضافت حصة واحدة بس", len(st["timetable"]) == 4, st["timetable"])

    # ---------- ٤) كله غلط → مفيش إضافة
    ok, msg = plus.class_import("يوم 1 مادة", plus.load())
    check("كله غلط مرفوض", ok is False, msg)
    check("الحصص ما اتغيرتش", len(plus.load()["timetable"]) == 4, plus.load()["timetable"])

    # ---------- ٥) استيراد أسئلة
    ok, msg = plus.doubts_import("fiqh", "إزاي أحسب نصيب الأم؟ | إيه شروط الوضوء؟", plus.load())
    check("الأسئلة اتسجلت", ok is True, msg)
    check("الرسالة فيها ٢", "<b>2</b>" in msg, msg)
    st = plus.load()
    check("سؤالين في الحالة", len(st["doubts"]) == 2, st["doubts"])
    check("المادة صح", all(r["sid"] == "fiqh" for r in st["doubts"]), st["doubts"])

    ok, msg = plus.doubts_import("xxx", "سؤال", plus.load())
    check("مادة غلط مرفوضة", ok is False, msg)
    ok, msg = plus.doubts_import("fiqh", "", plus.load())
    check("نص فاضي مرفوض", ok is False, msg)
    ok, msg = plus.doubts_import("fiqh", "سؤال تالت | سؤال رابع", plus.load())
    check("دفعة تانية اتسجلت", ok is True, msg)
    check("بقى ٤ أسئلة", len(plus.load()["doubts"]) == 4, plus.load()["doubts"])
    check("الرسالة فيها العدد المفتوح", "4" in msg, msg)

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
