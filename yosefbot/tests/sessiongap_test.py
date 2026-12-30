#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /sessiongap + /mbrate في البوت الخاص."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-sg-")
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
    t = plus.now_local().date()

    # ---------- 1) إيقاع الجلسات
    txt = plus.session_gap_text(plus.load())
    check("من غير جلسات بيقول", "/focus 25" in txt, txt[:160])

    st = plus.load()
    st["sessions_log"] = [
        {"ts": t.isoformat() + "T09:00:00", "min": 25},
        {"ts": t.isoformat() + "T19:00:00", "min": 25},
        {"ts": (t - dt.timedelta(days=1)).isoformat() + "T10:00:00", "min": 25},
    ]
    plus.save(st)

    rows = plus.session_gap_rows(plus.load())
    check("يومين", len(rows) == 2, rows)
    check("النهاردة جلسة٢", rows[0]["n"] == 2, rows[0])
    check("فجوة ١٠ ساعات", int(round(rows[0]["max_gap"])) == 10, rows[0])
    check("امبارح جلسة واحدة", rows[1]["max_gap"] is None, rows[1])
    txt = plus.session_gap_text(plus.load())
    check("النص فيه أطول فجوة", "أطول فجوة" in txt, txt[:400])
    check("النص فيه نصيحة", "فجوة" in txt, txt[:500])

    # ---------- 2) نسبة إصلاح الغلطات
    txt = plus.mb_rate_text(plus.load())
    check("من غير غلطات بيقول", "/mb" in txt, txt[:160])

    st = plus.load()
    st["mistake_bank"] = [
        {"d": t.isoformat(), "sid": "fiqh", "what": "غلطة ١", "fixed": t.isoformat()},
        {"d": t.isoformat(), "sid": "fiqh", "what": "غلطة ٢", "fixed": ""},
        {"d": t.isoformat(), "sid": "alg", "what": "غلطة ٣", "fixed": ""},
        {"d": t.isoformat(), "sid": "alg", "what": "غلطة ٤", "fixed": ""},
    ]
    plus.save(st)

    d = plus.mb_rate(plus.load())
    check("٤ غلطات", d["total"] == 4, d)
    check("١ اتصلحت", d["fixed"] == 1, d)
    check("٣ مفتوحة", d["open"] == 3, d)
    txt = plus.mb_rate_text(plus.load())
    check("النص فيه النسبة", "25%" in txt, txt[:400])
    check("النص فيه فاضل", "فاضل" in txt, txt[:400])
    check("النص فيه أقل مواد", "أقل مواد" in txt, txt[:500])

    res = plus.handle_command("/sessiongap")
    check("أمر الإيقاع شغال", bool(res and res[0]), res)
    res2 = plus.handle_command("/mbrate")
    check("أمر النسبة شغال", bool(res2 and res2[0]), res2)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات إيقاع الجلسات ونسبة الإصلاح ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
