#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: نتايج بالجملة /resultimport + سبب لكذا غلطة /mbwhy (البوت الخاص).

    python yosefbot/tests/resultimport_mbwhy_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-ri-")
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

    # ---------- resultimport
    ok, msg = plus.import_results("xyz", "18/20", st=plus.load())
    check("مادة مش موجودة", ok is False and "مش موجودة" in msg, msg)
    ok, msg = plus.import_results("fiqh", "", st=plus.load())
    check("فاضي مرفوض", ok is False and "resultimport" in msg, msg)
    ok, msg = plus.import_results("fiqh", "abc, 5/0", st=plus.load())
    check("كله غلط", ok is False and "مفيش نتيجة صحيحة" in msg, msg)

    ok, msg = plus.import_results("fiqh", "18/20, 15/20، 12/20", st=plus.load())
    st = plus.load()
    rows = st["exam_results"]["fiqh"]
    check("٣ نتايج", ok is True and len(rows) == 3, (msg, rows))
    check("التانية ١٥", float(rows[1]["s"]) == 15.0, rows[1])
    check("التاريخ متسجل", bool(rows[0].get("d")), rows[0])

    ok, msg = plus.import_results("fiqh", "10/20, 25/20", st=plus.load())
    st = plus.load()
    check("الصح بس", ok is True and len(st["exam_results"]["fiqh"]) == 4, st["exam_results"])
    check("الغلط بيتخطى", "اتخطى" in msg, msg)

    # ---------- mbwhy
    ok, msg = plus.set_miss_reason_bulk("1", "", st=plus.load())
    check("سبب فاضي مرفوض", ok is False and "/mbwhy" in msg, msg)
    ok, msg = plus.set_miss_reason_bulk("x", "نسيان", st=plus.load())
    check("أرقام مش أرقام", ok is False and "أرقام الغلطات" in msg, msg)

    plus.add_mistake_item("fiqh", "غلطة أولى", st=plus.load())
    plus.add_mistake_item("alg", "غلطة تانية", st=plus.load())
    plus.add_mistake_item("fiqh", "غلطة تالتة", st=plus.load())
    st = plus.load()
    check("٣ غلطات", len(st["mistake_bank"]) == 3, st["mistake_bank"])

    plus.fix_mistake_item("1", st=plus.load())
    ok, msg = plus.set_miss_reason_bulk("1,2", "نسيان", st=plus.load())
    st = plus.load()
    check("اتحدد السبب", ok is True, msg)
    open_rows = plus.mistake_bank_rows(st)
    check("المفتوح ٢", len(open_rows) == 2, open_rows)
    check("السبب على المفتوح الأول", open_rows[0]["n"] == 1, open_rows[0])
    whys = [str(it.get("why") or "") for it in st["mistake_bank"] if not it.get("fixed")]
    check("السبب مكتوب", whys == ["نسيان", "نسيان"], whys)
    check("المقفولة ما اتلمستش",
          str([it for it in st["mistake_bank"] if it.get("fixed")][0].get("why") or "") == "",
          st["mistake_bank"][0])

    ok, msg = plus.set_miss_reason_bulk("1,7", "غفلة", st=plus.load())
    st = plus.load()
    check("رقم بره المدى بيتخطى", ok is True and "7" in msg, msg)
    whys = [str(it.get("why") or "") for it in st["mistake_bank"] if not it.get("fixed")]
    check("الأول اتغير والتاني زي ما هو", whys == ["غفلة", "نسيان"], whys)

    ok, msg = plus.set_miss_reason_bulk("9", "نسيان", st=plus.load())
    check("مفيش أرقام موجودة", ok is False and "مفيش غلطة" in msg, msg)

    # ---------- الأوامر موصولة
    res = plus.handle_command("/resultimport alg 9/10, 8/10")
    check("أمر /resultimport شغال", bool(res) and bool(res[0]), (res or [""])[0][:80])
    res = plus.handle_command("/resultimport")
    check("أمر /resultimport من غير وسائط", bool(res) and "/resultimport" in res[0],
          (res or [""])[0][:120])
    res = plus.handle_command("/mbwhy 1 قراءة السؤال")
    check("أمر /mbwhy شغال", bool(res) and bool(res[0]), (res or [""])[0][:80])
    res = plus.handle_command("/mbwhy")
    check("أمر /mbwhy من غير وسائط", bool(res) and "/mbwhy" in res[0],
          (res or [""])[0][:120])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات النتايج بالجملة وأسباب الغلطات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
