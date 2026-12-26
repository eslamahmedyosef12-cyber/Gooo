#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: تذكيرات بالجملة /remindersimport + تفريغ الخطة /planclear (البوت الخاص).

    python yosefbot/tests/remindersimport_planclear_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-rp2-")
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

    # ---------- remindersimport
    ok, msg = plus.import_reminders("", st=plus.load())
    check("فاضي مرفوض", ok is False and "remindersimport" in msg, msg)
    ok, msg = plus.import_reminders("abc", st=plus.load())
    check("شكل غلط", ok is False and "مفيش تذكير جديد" in msg, msg)
    ok, msg = plus.import_reminders("25:00 فقه", st=plus.load())
    check("وقت غلط", ok is False, msg)

    ok, msg = plus.import_reminders("18:30 فقه, 20:00 جبر", st=plus.load())
    st = plus.load()
    rows = st["reminders"]
    check("٢ تذكيرات", ok is True and len(rows) == 2, (msg, rows))
    check("الوقت اتظبط", rows[0]["at"] == "18:30" and rows[1]["at"] == "20:00", rows)
    check("المادة متسجلة", rows[0]["t"] == "فقه", rows[0])
    check("مشغل", rows[0]["on"] is True, rows[0])

    ok, msg = plus.import_reminders("18:30 فقه, 7:05 رياضة", st=plus.load())
    st = plus.load()
    check("المكرر بيتخطى", ok is True and len(st["reminders"]) == 3, st["reminders"])
    check("الوقت بيتظبط بصفر", st["reminders"][2]["at"] == "07:05", st["reminders"][2])

    ok, msg = plus.import_reminders("18:30 فقه", st=plus.load())
    check("كله مكرر مرفوض", ok is False, msg)

    # ---------- planclear
    ok, msg = plus.clear_plan(st=plus.load())
    check("خطة فاضية", ok is False and "فاضية" in msg, msg)

    plus.plan_move("fiqh::الوضوء", plus.today(), st=plus.load())
    plus.plan_move("alg::المعادلات", plus.today(), st=plus.load())
    ok, msg = plus.clear_plan(st=plus.load())
    st = plus.load()
    check("من غير تأكيد مابيفرغش", ok is False and "2" in msg, msg)
    check("الخطة لسه", len(st["plan_assigned"]) == 2, st["plan_assigned"])
    check("الرسالة فيها الأمر", "/planclear yes" in msg, msg)

    ok, msg = plus.clear_plan("no", st=plus.load())
    check("رفض", ok is False, msg)

    ok, msg = plus.clear_plan("yes", st=plus.load())
    st = plus.load()
    check("اتفرغت", ok is True and st["plan_assigned"] == {}, st["plan_assigned"])
    check("الرسالة فيها العدد", "2" in msg, msg)
    check("الملفات نفسها لسه", "الوضوء" in plus.file_titles("fiqh"),
          plus.file_titles("fiqh"))

    # ---------- الأوامر موصولة
    res = plus.handle_command("/remindersimport 21:00 فقه")
    check("أمر /remindersimport شغال", bool(res) and bool(res[0]), (res or [""])[0][:80])
    res = plus.handle_command("/remindersimport")
    check("أمر /remindersimport من غير وسائط", bool(res) and "/remindersimport" in res[0],
          (res or [""])[0][:120])
    res = plus.handle_command("/planclear")
    check("أمر /planclear من غير وسائط", bool(res) and ("فاضية" in res[0] or "planclear" in res[0]),
          (res or [""])[0][:120])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات التذكيرات بالجملة وتفريغ الخطة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
