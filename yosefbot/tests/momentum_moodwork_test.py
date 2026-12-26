#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: زخمك /momentum + طاقتك مقابل شغلك /moodwork (البوت الخاص).

    python yosefbot/tests/momentum_moodwork_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-mm-")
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


def day(offset):
    return (dt.date.fromisoformat(plus.today()) - dt.timedelta(days=offset)).isoformat()


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}, {"t": "الصلاة"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}]},
    ])

    # ---------- حالة فاضية
    st = plus.load()
    check("زخمي فاضي", "مفيش نشاط" in plus.momentum_text(st), plus.momentum_text(st)[:150])
    check("طاقتي فاضية", "لسه مسجلتش" in plus.mood_work_text(st), plus.mood_work_text(st)[:150])

    # ---------- نزرع بيانات
    st = plus.load()
    st["sessions_log"] = [
        {"ts": day(1) + "T10:00:00", "min": 40, "item": "الوضوء"},
        {"ts": day(0) + "T09:00:00", "min": 25, "item": "الصلاة"},
        {"ts": day(0) + "T20:00:00", "min": 50, "item": "المعادلات"},
        {"ts": day(6) + "T10:00:00", "min": 90, "item": "الوضوء"},
    ]
    st["minutes_by_day"] = {day(0): 120, day(1): 60, day(2): 10, day(6): 30, day(100): 99}
    st["items"] = {
        "fiqh::الوضوء": {"done": day(0)},
        "fiqh::الصلاة": {"done": day(0)},
        "alg::المعادلات": {"done": day(6)},
    }
    st["misses"] = [{"d": day(0), "sid": "fiqh", "why": "نسيان"}]
    st["mood"] = {day(0): 5, day(1): 4, day(2): 2, day(6): 1, day(100): 3, "خربان": 4}
    plus.save(st)

    # ---------- /momentum
    cur, prev, days = plus.momentum_window(None, 3)
    check("نافذة ٣ أيام", days == 3, days)
    check("دقايق الفترة الحالية", cur["min"] == 190, cur)
    check("جلسات الفترة الحالية", cur["sessions"] == 3, cur)
    check("ملفات الفترة الحالية", cur["files"] == 2, cur)
    check("غلطات الفترة الحالية", cur["misses"] == 1, cur)
    check("الفترة اللي قبلها فاضية", prev["min"] == 0 and prev["sessions"] == 0, prev)

    txt = plus.momentum_text(None, 3)
    check("عنوان الزخم", "زخمك" in txt, txt[:200])
    check("فيه 190", "190" in txt, txt[:400])
    check("طالع", "🔼" in txt, txt[:400])

    txt7 = plus.momentum_text(None, 7)
    check("نافذة ٧ أيام", "220" in txt7, txt7[:300])
    _c14, _p14, d14 = plus.momentum_window(None, 99)
    check("سقف النافذة", d14 == 14, d14)

    # ---------- /moodwork
    rows = plus.mood_work_rows(None, 60)
    levels = [r[0] for r in rows]
    check("٤ مستويات في المدى", levels == [1, 2, 4, 5], rows)
    check("اليوم القديم مستبعد", 3 not in levels, rows)
    by = {r[0]: r for r in rows}
    check("متوسط دقايق الطاقة ٥", by[5][2] == 120, by[5])
    check("متوسط ملفات الطاقة ٥", by[5][3] == 2.0, by[5])
    check("متوسط دقايق الطاقة ٢", by[2][2] == 10, by[2])

    txt = plus.mood_work_text()
    check("عنوان طاقتي", "طاقتك مقابل شغلك" in txt, txt[:200])
    check("فيه اسم المستوى", "٥ — نشيط" in txt, txt[:400])
    check("فيه الملفات", "2 ملف/يوم" in txt, txt[:400])
    check("فيه المقارنة", "أحسن شغل في أيام" in txt, txt[:600])

    # ---------- من الأوامر
    out = plus.handle_command("/momentum")
    check("أمر /momentum شغال", out and "زخمك" in out[0], (out or [None])[0])
    out = plus.handle_command("/momentum 7")
    check("momentum بعدد أيام", out and "220" in out[0], (out or [None])[0])
    out = plus.handle_command("/زخمي")
    check("زخمي بالعربي", out and "زخمك" in out[0], (out or [None])[0])
    out = plus.handle_command("/momentum كلام")
    check("مدخل غلط يرجع ٣ أيام", out and "آخر 3 يوم" in out[0], (out or [None])[0])
    out = plus.handle_command("/moodwork")
    check("أمر /moodwork شغال", out and "طاقتك مقابل شغلك" in out[0], (out or [None])[0])
    out = plus.handle_command("/طاقتي_وشغلي")
    check("طاقتي وشغلي بالعربي", out and "طاقتك مقابل شغلك" in out[0], (out or [None])[0])

    # ---------- /records القديم ما اتلغبطش
    out = plus.handle_command("/records")
    check("records القديم شغال", out and "أفضل أرقامك" in out[0], (out or [None])[0])

    # ---------- الدليل
    h = plus.help_text()
    check("الدليل فيه momentum", "/momentum" in h, "")
    check("الدليل فيه moodwork", "/moodwork" in h, "")
    check("records مش متكرر", h.count("/records") == 1, h.count("/records"))

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الزخم والطاقة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
