#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /kitadd + /kitdel + /notesgap في البوت الخاص."""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-ka-")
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

    # ---------- 1) تعديل الشنطة
    before = len(plus.kit_items(plus.load()))
    ok, msg = plus.kit_add("آلة حاسبة علمية")
    check("اتضافت", ok and "آلة حاسبة علمية" in msg, msg)
    items = plus.kit_items(plus.load())
    check("العدد زاد", len(items) == before + 1, len(items))
    check("آخر واحدة هي", items[-1]["t"] == "آلة حاسبة علمية", items[-1])

    ok2, msg2 = plus.kit_add("آلة حاسبة علمية")
    check("التكرار مرفوض", not ok2 and "موجودة" in msg2, msg2)

    ok3, msg3 = plus.kit_add("")
    check("الفاضي مرفوض", not ok3, msg3)

    ok4, msg4 = plus.kit_del(str(len(items)))
    check("اتمسحت", ok4 and "اتمسحت" in msg4, msg4)
    check("العدد رجع", len(plus.kit_items(plus.load())) == before, len(plus.kit_items(plus.load())))

    ok5, msg5 = plus.kit_del("99")
    check("رقم غلط مرفوض", not ok5 and "مفيش" in msg5, msg5)
    ok6, msg6 = plus.kit_del("abc")
    check("غير رقم مرفوض", not ok6, msg6)

    # ---------- 2) أخطاء بدون ملاحظات
    txt = plus.notes_gap_text(plus.load())
    check("من غير بيانات بيقول", "/mb" in txt, txt[:160])

    st = plus.load()
    st["mistake_bank"] = [
        {"sid": "fiqh", "t": "غلطة في الوضوء"},
        {"sid": "fiqh", "t": "غلطة في الصلاة"},
        {"sid": "alg", "t": "غلطة في المعادلات"},
        {"sid": "alg", "t": "اتصلحت", "fixed": "2026-12-01"},
    ]
    st["notes"] = {"alg::المعادلات": "راجع الخطوات"}
    plus.save(st)

    rows = plus.notes_gap_rows(plus.load())
    by = {r["sid"]: r for r in rows}
    check("الفقه غلطتين", by["fiqh"]["mis"] == 2, by.get("fiqh"))
    check("الفقه مفيش ملاحظات", by["fiqh"]["notes"] == 0, by.get("fiqh"))
    check("الجبر غلطة واحدة", by["alg"]["mis"] == 1, by.get("alg"))
    check("الجبر ملاحظة واحدة", by["alg"]["notes"] == 1, by.get("alg"))

    txt = plus.notes_gap_text(plus.load())
    check("النص فيه الفقه", "الفقه" in txt, txt[:400])
    check("النص فيه نصيحة ملاحظة", "/note fiqh" in txt, txt[:400])

    res = plus.handle_command("/kitadd قلم أزرق")
    check("أمر الإضافة شغال", bool(res and res[0]), res)
    res2 = plus.handle_command("/kitdel 1")
    check("أمر المسح شغال", bool(res2 and res2[0]), res2)
    res3 = plus.handle_command("/notesgap")
    check("أمر الفجوة شغال", bool(res3 and res3[0]), res3)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات الشنطة والأخطاء بلا ملاحظات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
