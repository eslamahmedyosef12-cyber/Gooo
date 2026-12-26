#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: غلطات بالجملة /mbimport + أهداف بالجملة /targetsimport (البوت الخاص).

    python yosefbot/tests/mbimport_targetsimport_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-mi-")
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

    # ---------- mbimport
    ok, msg = plus.import_mistakes("xyz", "غلطة", st=plus.load())
    check("مادة مش موجودة", ok is False and "مش موجودة" in msg, msg)
    ok, msg = plus.import_mistakes("fiqh", "", st=plus.load())
    check("فاضي مرفوض", ok is False and "mbimport" in msg, msg)

    ok, msg = plus.import_mistakes("fiqh", "نسيت الترتيب، غلطت في الإشارة, مقريتش السؤال",
                                   st=plus.load())
    st = plus.load()
    bank = st["mistake_bank"]
    check("٣ غلطات", ok is True and len(bank) == 3, (msg, bank))
    check("الفاصلة العربي شغالة", any("غلطت في الإشارة" == b["what"] for b in bank), bank)
    check("المادة صح", all(b["sid"] == "fiqh" for b in bank), bank)
    check("مفتوحة", all(not b.get("fixed") for b in bank), bank)

    ok, msg = plus.import_mistakes("fiqh", "نسيت الترتيب, حاجة جديدة", st=plus.load())
    st = plus.load()
    check("المكرر بيتخطى", ok is True and len(st["mistake_bank"]) == 4, st["mistake_bank"])
    check("الرسالة فيها المتخطى", "كانت موجودة" in msg, msg)

    ok, msg = plus.import_mistakes("fiqh", "نسيت الترتيب", st=plus.load())
    check("كله موجود مرفوض", ok is False and "موجودة" in msg, msg)

    # ---------- targetsimport
    ok, msg = plus.import_targets("", st=plus.load())
    check("فاضي مرفوض", ok is False and "targetsimport" in msg, msg)
    ok, msg = plus.import_targets("xyz 90", st=plus.load())
    check("مادة مش موجودة", ok is False and "مفيش هدف صحيح" in msg, msg)

    ok, msg = plus.import_targets("fiqh 90, alg 85%", st=plus.load())
    st = plus.load()
    check("هدفين", ok is True and len(st["targets"]) == 2, (msg, st["targets"]))
    check("فقه ٩٠", float(st["targets"]["fiqh"]) == 90.0, st["targets"])
    check("جبر ٨٥", float(st["targets"]["alg"]) == 85.0, st["targets"])
    check("الرسالة فيها العدد", "2" in msg, msg)

    ok, msg = plus.import_targets("fiqh 95, alg 0, xyz 80", st=plus.load())
    st = plus.load()
    check("الصح بس بيتحدد", ok is True and float(st["targets"]["fiqh"]) == 95.0, st["targets"])
    check("الغلط بيتخطى", "اتخطى" in msg and "2" in msg, msg)

    # ---------- الأوامر موصولة
    res = plus.handle_command("/mbimport fiqh غلطة تالتة")
    check("أمر /mbimport شغال", bool(res) and bool(res[0]), (res or [""])[0][:80])
    res = plus.handle_command("/mbimport")
    check("أمر /mbimport من غير وسائط", bool(res) and "/mbimport" in res[0],
          (res or [""])[0][:120])
    res = plus.handle_command("/targetsimport fiqh 88")
    check("أمر /targetsimport شغال", bool(res) and bool(res[0]), (res or [""])[0][:80])
    res = plus.handle_command("/targetsimport")
    check("أمر /targetsimport من غير وسائط", bool(res) and "/targetsimport" in res[0],
          (res or [""])[0][:120])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الإدخال بالجملة للغلطات والأهداف ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
