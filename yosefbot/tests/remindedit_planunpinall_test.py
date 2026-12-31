#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /remindedit (تعديل تذكير) + /planunpinall (فك التثبيت) — يوسف بوت."""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-rei-")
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
    ])

    # ---------- ١) تعديل تذكير
    ok, msg = plus.remind_edit("1", "18:30", "", plus.load())
    check("مفيش تذكيرات مرفوض", ok is False, msg)
    plus.add_reminder("فقه", "18:30", plus.load())
    plus.add_reminder("نحو", "20:00", plus.load())
    st = plus.load()
    check("٢ تذكيرات", len(st["reminders"]) == 2, st["reminders"])

    ok, msg = plus.remind_edit("1", "19:15", "", plus.load())
    check("تغيير الوقت نجح", ok is True, msg)
    check("الرسالة فيها الوقت", "19:15" in msg, msg)
    st = plus.load()
    check("الوقت اتغير", st["reminders"][0]["at"] == "19:15", st["reminders"][0])
    check("التاني ما اتلمسش", st["reminders"][1]["at"] == "20:00", st["reminders"][1])

    ok, msg = plus.remind_edit("1", "راجع الفقه", "", plus.load())
    check("تغيير النص نجح", ok is True, msg)
    st = plus.load()
    check("النص اتغير", st["reminders"][0]["t"] == "راجع الفقه", st["reminders"][0])

    ok, msg = plus.remind_edit("2", "21:00", "نحو تاني", plus.load())
    check("وقت ونص مع بعض", ok is True, msg)
    st = plus.load()
    check("الاتنين اتغيروا", st["reminders"][1]["at"] == "21:00"
          and st["reminders"][1]["t"] == "نحو تاني", st["reminders"][1])

    ok, msg = plus.remind_edit("9", "18:00", "", plus.load())
    check("رقم كبير مرفوض", ok is False, msg)
    ok, msg = plus.remind_edit("", "18:00", "", plus.load())
    check("من غير رقم مرفوض", ok is False, msg)
    ok, msg = plus.remind_edit("1", "", "", plus.load())
    check("من غير تغيير مرفوض", ok is False, msg)
    ok, msg = plus.remind_edit("1", "25:99", "", plus.load())
    check("وقت غلط مرفوض", ok is False, msg)

    # ---------- ٢) فك تثبيت الخطة
    ok, msg = plus.plan_unpin_all(plus.load())
    check("مفيش مثبت مرفوض", ok is False, msg)

    st = plus.load()
    st["plan_pin"] = {"fiqh::الوضوء": 1, "fiqh::الصلاة": 1}
    plus.save(st)
    ok, msg = plus.plan_unpin_all(plus.load())
    check("فك التثبيت نجح", ok is True, msg)
    check("الرسالة فيها ٢", "<b>2</b>" in msg, msg)
    check("الخطة فاضية من التثبيت", plus.load()["plan_pin"] == {}, plus.load()["plan_pin"])

    ok, msg = plus.plan_unpin_all(plus.load())
    check("تاني مرة مرفوض", ok is False, msg)

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
