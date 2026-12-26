#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: اقفل غلطات مادة /mbfixall + امتحانات بالجملة /examsimport (البوت الخاص).

    python yosefbot/tests/mbfixall_examsimport_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-mf-")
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
    today = plus.now_local().date()

    # ---------- mbfixall
    ok, msg = plus.fix_all_mistakes("xyz", st=plus.load())
    check("مادة مش موجودة", ok is False and "مش موجودة" in msg, msg)
    ok, msg = plus.fix_all_mistakes("fiqh", st=plus.load())
    check("مفيش غلطات", ok is False and "مفيش غلطات" in msg, msg)

    plus.add_mistake_item("fiqh", "غلطة ١", st=plus.load())
    plus.add_mistake_item("fiqh", "غلطة ٢", st=plus.load())
    plus.add_mistake_item("alg", "غلطة ٣", st=plus.load())

    ok, msg = plus.fix_all_mistakes("fiqh", st=plus.load())
    st = plus.load()
    check("من غير تأكيد مابيقفلش", ok is False and "2" in msg, msg)
    check("الغلطات لسه مفتوحة",
          len([i for i in st["mistake_bank"] if not i.get("fixed")]) == 3, st["mistake_bank"])
    check("الرسالة فيها التأكيد", "/mbfixall fiqh yes" in msg, msg)

    ok, msg = plus.fix_all_mistakes("fiqh", "no", st=plus.load())
    check("رفض بكلمة تانية", ok is False, msg)

    ok, msg = plus.fix_all_mistakes("fiqh", "yes", st=plus.load())
    st = plus.load()
    open_rows = [i for i in st["mistake_bank"] if not i.get("fixed")]
    check("اتقفلت", ok is True and len(open_rows) == 1, st["mistake_bank"])
    check("الفاضل من الجبر", open_rows[0]["sid"] == "alg", open_rows)
    check("الرسالة فيها العدد", "2" in msg, msg)
    ok, msg = plus.fix_all_mistakes("fiqh", "yes", st=plus.load())
    check("مفيش حاجة تتقفل تاني", ok is False, msg)

    # ---------- examsimport
    ok, msg = plus.import_exams("", st=plus.load())
    check("فاضي مرفوض", ok is False and "examsimport" in msg, msg)
    ok, msg = plus.import_exams("xyz 2026-12-28", st=plus.load())
    check("مادة مش موجودة", ok is False and "مفيش تاريخ صحيح" in msg, msg)

    d1 = (today + dt.timedelta(days=5)).isoformat()
    d2 = (today + dt.timedelta(days=12)).isoformat()
    ok, msg = plus.import_exams("fiqh %s, alg %s" % (d1, d2), st=plus.load())
    st = plus.load()
    check("امتحانين", ok is True and len(st["exams"]) == 2, (msg, st["exams"]))
    check("فقه صح", st["exams"]["fiqh"] == d1, st["exams"])
    check("جبر صح", st["exams"]["alg"] == d2, st["exams"])
    check("الرسالة فيها العدد", "2" in msg, msg)

    ok, msg = plus.import_exams("fiqh 32/13/2026, alg %s" % d2, st=plus.load())
    st = plus.load()
    check("الغلط بيتخطى", ok is True and "اتخطى" in msg, msg)
    check("الجبر اتحدد", st["exams"]["alg"] == d2, st["exams"])

    # ---------- الأوامر موصولة
    res = plus.handle_command("/mbfixall alg")
    check("أمر /mbfixall شغال", bool(res) and bool(res[0]), (res or [""])[0][:80])
    res = plus.handle_command("/mbfixall")
    check("أمر /mbfixall من غير وسائط", bool(res) and "/mbfixall" in res[0],
          (res or [""])[0][:120])
    res = plus.handle_command("/examsimport fiqh " + d1)
    check("أمر /examsimport شغال", bool(res) and bool(res[0]), (res or [""])[0][:80])
    res = plus.handle_command("/examsimport")
    check("أمر /examsimport من غير وسائط", bool(res) and "/examsimport" in res[0],
          (res or [""])[0][:120])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات إقفال غلطات المادة والامتحانات بالجملة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
