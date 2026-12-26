#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: تصفير درجات مادة /gradesclear + مسح جلسة غلط /sessiondel (البوت الخاص).

    python yosefbot/tests/gradesclear_sessiondel_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-gc-")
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

    # ---------- gradesclear
    ok, msg = plus.clear_grades("xyz", st=plus.load())
    check("مادة مش موجودة", ok is False and "مش موجودة" in msg, msg)
    ok, msg = plus.clear_grades("fiqh", st=plus.load())
    check("مفيش درجات", ok is False and "مفيش درجات" in msg, msg)

    plus.add_grade("fiqh", "18/20", st=plus.load())
    plus.add_grade("fiqh", "15/20", st=plus.load())
    plus.add_grade("alg", "9/10", st=plus.load())

    ok, msg = plus.clear_grades("fiqh", st=plus.load())
    st = plus.load()
    check("من غير تأكيد مابيمسحش", ok is False and "2" in msg, msg)
    check("الدرجات لسه", len(st["grades"]["fiqh"]) == 2, st["grades"])
    check("الرسالة فيها الأمر", "/gradesclear fiqh yes" in msg, msg)

    ok, msg = plus.clear_grades("fiqh", "no", st=plus.load())
    check("رفض بكلمة تانية", ok is False, msg)

    ok, msg = plus.clear_grades("fiqh", "yes", st=plus.load())
    st = plus.load()
    check("اتمسحت", ok is True and st["grades"]["fiqh"] == [], st["grades"])
    check("الرسالة فيها العدد", "2" in msg, msg)
    check("الجبر ما اتلمسش", len(st["grades"]["alg"]) == 1, st["grades"]["alg"])
    ok, msg = plus.clear_grades("fiqh", "yes", st=plus.load())
    check("مفيش حاجة تمسح تاني", ok is False and "مفيش درجات" in msg, msg)

    # ---------- sessiondel
    ok, msg = plus.del_session("x", st=plus.load())
    check("رقم مش رقم", ok is False and "sessiondel" in msg, msg)
    ok, msg = plus.del_session("1", st=plus.load())
    check("مفيش جلسات", ok is False and "مفيش جلسة" in msg, msg)

    st = plus.load()
    st["sessions_log"] = [
        {"ts": "2026-12-20 10:00:00", "min": 25},
        {"ts": "2026-12-21 10:00:00", "min": 30},
        {"ts": "2026-12-22 10:00:00", "min": 20},
    ]
    st["minutes"] = 75
    plus.save(st)

    ok, msg = plus.del_session("9", st=plus.load())
    check("رقم بره المدى", ok is False and "مفيش جلسة رقم 9" in msg, msg)

    ok, msg = plus.del_session("1", st=plus.load())
    st = plus.load()
    check("اتشالت الأحدث", ok is True and len(st["sessions_log"]) == 2, st["sessions_log"])
    check("الأحدث هي اللي راحت",
          all(r["ts"] != "2026-12-22 10:00:00" for r in st["sessions_log"]), st["sessions_log"])
    check("الدقايق نقصت ٢٠", int(st["minutes"]) == 55, st["minutes"])
    check("الرسالة فيها المدة", "20" in msg, msg)

    ok, msg = plus.del_session("2", st=plus.load())
    st = plus.load()
    check("اتشالت الأقدم", ok is True and len(st["sessions_log"]) == 1, st["sessions_log"])
    check("الفاضلة هي ٢١", st["sessions_log"][0]["ts"] == "2026-12-21 10:00:00", st["sessions_log"])
    check("الدقايق ٣٠", int(st["minutes"]) == 30, st["minutes"])

    # ---------- الأوامر موصولة
    res = plus.handle_command("/gradesclear alg")
    check("أمر /gradesclear شغال", bool(res) and bool(res[0]), (res or [""])[0][:80])
    res = plus.handle_command("/gradesclear")
    check("أمر /gradesclear من غير وسائط", bool(res) and "/gradesclear" in res[0],
          (res or [""])[0][:120])
    res = plus.handle_command("/sessiondel 1")
    check("أمر /sessiondel شغال", bool(res) and bool(res[0]), (res or [""])[0][:80])
    res = plus.handle_command("/sessiondel")
    check("أمر /sessiondel من غير وسائط", bool(res) and "/sessiondel" in res[0],
          (res or [""])[0][:120])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات تصفير الدرجات ومسح الجلسة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
