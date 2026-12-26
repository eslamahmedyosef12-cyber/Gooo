#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: إدخال درجات بالجملة /gradesimport + إضافة ملفات بالجملة /addmany (البوت الخاص).

    python yosefbot/tests/gradesimport_addmany_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-gi-")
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

    # ---------- gradesimport
    ok, msg = plus.import_grades("xyz", "18/20", st=plus.load())
    check("مادة مش موجودة", ok is False and "مش موجودة" in msg, msg)
    ok, msg = plus.import_grades("fiqh", "", st=plus.load())
    check("فاضي مرفوض", ok is False and "gradesimport" in msg, msg)
    ok, msg = plus.import_grades("fiqh", "abc, xyz", st=plus.load())
    check("كله غلط", ok is False and "مفيش درجة صحيحة" in msg, msg)

    ok, msg = plus.import_grades("fiqh", "18/20, 15/20، 12/20*40", st=plus.load())
    st = plus.load()
    rows = st["grades"]["fiqh"]
    check("٣ درجات اتسجلوا", ok is True and len(rows) == 3, (msg, rows))
    check("الفواصل العربي شغالة", float(rows[1]["s"]) == 15.0, rows[1])
    check("الوزن اتسجل", float(rows[2].get("w") or 0) == 40.0, rows[2])
    check("الرسالة فيها العدد", "3" in msg, msg)

    ok, msg = plus.import_grades("fiqh", "10/20, 25/20, 5/0", st=plus.load())
    st = plus.load()
    check("الصح بس اللي بيتسجل", ok is True and len(st["grades"]["fiqh"]) == 4, st["grades"]["fiqh"])
    check("الرسالة فيها المتخطى", "اتخطى" in msg and "2" in msg, msg)
    check("الدرجة الصح اتسجلت", float(st["grades"]["fiqh"][-1]["s"]) == 10.0,
          st["grades"]["fiqh"][-1])

    # ---------- addmany
    ok, msg = plus.add_many_items("xyz", "ملف", st=plus.load())
    check("مادة مش موجودة", ok is False and "مش موجودة" in msg, msg)
    ok, msg = plus.add_many_items("fiqh", "", st=plus.load())
    check("فاضي مرفوض", ok is False and "addmany" in msg, msg)

    ok, msg = plus.add_many_items("fiqh", "المراجعة, التلخيص", st=plus.load())
    st = plus.load()
    check("٢ ملفات اتضافوا", ok is True, msg)
    check("الملفات في الحالة", (st["custom_items"].get("fiqh") or []) == ["المراجعة", "التلخيص"],
          st["custom_items"])
    check("ظاهرين في المادة", "المراجعة" in plus.file_titles("fiqh")
          and "التلخيص" in plus.file_titles("fiqh"), plus.file_titles("fiqh"))

    ok, msg = plus.add_many_items("fiqh", "المراجعة, جديد", st=plus.load())
    st = plus.load()
    check("المكرر بيتخطى", ok is True and "جديد" in (st["custom_items"]["fiqh"] or []),
          st["custom_items"]["fiqh"])
    check("الرسالة فيها الموجود", "موجودين" in msg, msg)

    ok, msg = plus.add_many_items("fiqh", "المراجعة", st=plus.load())
    check("كله موجود مرفوض", ok is False and "مفيش ملف جديد" in msg, msg)

    # ---------- الأوامر موصولة
    res = plus.handle_command("/gradesimport alg 9/10, 8/10")
    check("أمر /gradesimport شغال", bool(res) and bool(res[0]), (res or [""])[0][:80])
    res = plus.handle_command("/gradesimport")
    check("أمر /gradesimport من غير وسائط", bool(res) and "/gradesimport" in res[0],
          (res or [""])[0][:120])
    res = plus.handle_command("/addmany alg تدريب")
    check("أمر /addmany شغال", bool(res) and bool(res[0]), (res or [""])[0][:80])
    res = plus.handle_command("/addmany")
    check("أمر /addmany من غير وسائط", bool(res) and "/addmany" in res[0],
          (res or [""])[0][:120])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الإدخال بالجملة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
