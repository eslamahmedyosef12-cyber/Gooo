#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار جلسة التركيز على مادة ودقايق كل مادة (البوت الخاص).

    python yosefbot/tests/focus_subject_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-fs-")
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


def reset():
    st = plus.load()
    st["items"] = {}
    st["focus"] = None
    st["sessions_log"] = []
    st["minutes_by_day"] = {}
    st["minutes"] = 0
    st["focus_sessions"] = 0
    st["xp"] = 0
    plus.save(st)
    return plus.load()


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس 1"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس 1"}]},
        {"k": "nahw", "n": "النحو", "items": [{"t": "درس 1"}]},
    ])
    today = dt.date.today().isoformat()

    # ---------- مفيش جلسات
    reset()
    text = plus.focustats_text()
    check("من غير جلسات بيشرح", "مفيش جلسات" in text, text[:100])
    check("من غير جلسات مفيش دقايق", plus.minutes_by_subject() == {}, plus.minutes_by_subject())

    # ---------- جلسة على مادة
    reset()
    ok, msg, f = plus.focus_start_subject("fiqh", 25)
    check("الجلسة بدأت", ok and "الفقه" in msg, msg[:100])
    check("الجلسة مربوطة بالمادة", f and f.get("sid") == "fiqh", f)
    check("المدة ٢٥", f and f.get("minutes") == 25, f)

    plus.focus_finish()
    st = plus.load()
    log = st.get("sessions_log") or []
    check("الجلسة اتسجلت", len(log) == 1, log)
    check("السجل فيه المادة", log and log[0].get("sid") == "fiqh", log)
    check("الدقايق اتسجلت", log and log[0].get("min") == 25, log)

    # ---------- مادة غلط
    ok, msg, _f = plus.focus_start_subject("bad", 25)
    check("مادة غلط مرفوضة", not ok and "مش موجودة" in msg, msg)

    # ---------- دقايق لكل مادة
    reset()
    st = plus.load()
    st["sessions_log"] = [
        {"ts": today + "T10:00", "min": 30, "sid": "fiqh"},
        {"ts": today + "T18:00", "min": 20, "sid": "fiqh"},
        {"ts": today + "T20:00", "min": 45, "sid": "alg"},
        {"ts": today + "T21:00", "min": 15},
    ]
    plus.save(st)
    by = plus.minutes_by_subject()
    check("الفقه ٥٠ دقيقة", by.get("fiqh") == 50, by)
    check("الجبر ٤٥ دقيقة", by.get("alg") == 45, by)
    check("الجلسة من غير مادة مش محسوبة", "" not in by, by)

    text = plus.focustats_text()
    check("النص فيه الفقه", "الفقه" in text, text[:300])
    check("النص فيه الجبر", "الجبر" in text)
    check("النص فيه الإجمالي", "95" in text, text[:400])
    check("النص فيه أكتر مادة", "أكتر مادة" in text, text[:400])
    check("النص فيه المواد اللي مفيهاش تركيز", "مفيهاش تركيز" in text, text[-300:])

    # ---------- الأمر /focus fiqh 30
    reset()
    out = plus.handle_command("/focus fiqh 30", sections=plus.SECTIONS)
    check("أمر /focus بمادة", out and "الفقه" in out[0], out and out[0][:100])
    f = plus.focus_state()
    check("الأمر بدأ الجلسة على المادة", f and f.get("sid") == "fiqh" and f.get("minutes") == 30, f)

    # ---------- الأمر /focus 25 لسه شغال
    reset()
    out = plus.handle_command("/focus 25", sections=plus.SECTIONS)
    check("أمر /focus بالدقايق لسه شغال", out is not None, out and out[0][:60])

    # ---------- /focustats
    out = plus.handle_command("/focustats", sections=plus.SECTIONS)
    check("أمر /focustats شغال", out and "دقايق التركيز لكل مادة" in out[0], out and out[0][:80])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        for f in FAILS:
            print(" -", f)
        return 1
    print("كل اختبارات التركيز على مادة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
