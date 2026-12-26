#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: نومك حسب يوم الأسبوع /sleepday + ملاحظة على غلطة /mbnote (البوت الخاص).

    python yosefbot/tests/sleepday_mbnote_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-sd2-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس %d" % i} for i in range(1, 4)]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس %d" % i} for i in range(1, 3)]},
    ])
    st = plus.load()
    td = plus.now_local().date()

    # ---------- نومك حسب يوم الأسبوع
    check("من غير نوم", "مفيش نوم مسجل" in plus.sleep_day_text(st),
          plus.sleep_day_text(st)[:200])

    sat = plus.week_start_sat(td)
    mon = sat + dt.timedelta(days=2)
    st["sleep"] = {sat.isoformat(): 8.0, mon.isoformat(): 5.0}
    plus.save(st)
    st = plus.load()

    rows = plus.sleep_day(st)
    check("٧ أيام", len(rows) == 7, len(rows))
    check("السبت ٨ ساعات", rows[0]["avg"] == 8.0, rows[0])
    check("الاثنين ٥ ساعات", rows[2]["avg"] == 5.0, rows[2])
    check("أيام فاضية ٥", sum(1 for r in rows if r["n"] == 0) == 5, rows)

    txt = plus.sleep_day_text(st)
    check("النص فيه السبت", "السبت" in txt, txt[:400])
    check("النص فيه أكتر يوم", "أكتر يوم بتنام" in txt, txt[:500])
    check("النص فيه أقل يوم", "أقل يوم" in txt, txt[:600])

    # ---------- ملاحظة على غلطة
    st["mistake_bank"] = [
        {"d": td.isoformat(), "sid": "fiqh", "what": "نسيت الترتيب", "why": "", "fixed": ""},
        {"d": td.isoformat(), "sid": "alg", "what": "خلطت قانونين", "why": "", "fixed": ""},
    ]
    plus.save(st)
    st = plus.load()

    ok, msg = plus.add_bank_note("1", "", st=st)
    check("من غير نص مرفوض", ok is False, msg)
    ok, msg = plus.add_bank_note("9", "ملاحظة", st=st)
    check("رقم بره القائمة مرفوض", ok is False, msg)
    ok, msg = plus.add_bank_note("abc", "ملاحظة", st=st)
    check("رقم مش رقم مرفوض", ok is False, msg)

    ok, msg = plus.add_bank_note("1", "راجع قاعدة الترتيب", st=st)
    check("الملاحظة اتكتبت", ok is True and "الترتيب" in msg, msg)

    st = plus.load()
    rows = plus.mistake_bank_rows(st)
    check("الملاحظة محفوظة", rows[0]["note"] == "راجع قاعدة الترتيب", rows[0])
    check("التانية من غير ملاحظة", rows[1]["note"] == "", rows[1])

    txt = plus.mistake_bank_text(st)
    check("النص فيه الملاحظة", "راجع قاعدة الترتيب" in txt, txt[:500])

    # ---------- الأوامر موصولة
    for cmd in ("/sleepday", "/mbnote"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, bool(res) and bool(res[0]), (res or [""])[0][:80])
    res = plus.handle_command("/mbnote 2 راجع المسألة")
    check("أمر /mbnote بنص شغال", bool(res) and "اتكتبت" in res[0], (res or [""])[0][:80])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات النوم اليومي والملاحظة على الغلطة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
