#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: حصتك الجاية /classnext + نقل حصة /classswap (البوت الخاص).

    python yosefbot/tests/classnext_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-cn2-")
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

    # مفيش جدول
    check("مفيش حصص", "مفيش حصص في جدولك" in plus.class_next_text())
    check("مفيش جاية", plus.next_class() is None)

    today_d = plus.now_local().date()
    tomorrow = today_d + dt.timedelta(days=1)

    # حصة بكرة
    plus.class_add(plus.DAY_AR[tomorrow.weekday()], 2, "fiqh")
    nx = plus.next_class()
    check("الجاية بكرة", nx is not None and nx["step"] == 1, nx)
    check("المادة صح", nx["sid"] == "fiqh", nx)
    check("الحصة ٢", nx["p"] == 2, nx)

    t = plus.class_next_text()
    check("فيه بكرة", "بكرة" in t, t[:400])
    check("فيه الاسم", "الفقه" in t, t[:400])
    check("فيه الفاضل", "فاضل" in t and "2" in t, t[:500])

    # سؤال مفتوح
    plus.doubt_add("fiqh", "إزاي أحسب نصيب الأم؟")
    t = plus.class_next_text()
    check("فيه السؤال", "سؤال للمدرس" in t, t[:600])
    check("فيه نص السؤال", "نصيب الأم" in t, t[:700])

    # حصة النهارده قبل ما تعدّي
    morning = plus.now_local().replace(hour=7, minute=0, second=0, microsecond=0)
    plus.class_add(plus.DAY_AR[today_d.weekday()], 1, "alg")
    nx2 = plus.next_class(now=morning)
    check("النهارده الأول", nx2["step"] == 0 and nx2["sid"] == "alg", nx2)

    evening = plus.now_local().replace(hour=22, minute=0, second=0, microsecond=0)
    nx3 = plus.next_class(now=evening)
    check("بعد ما اليوم يخلص", nx3["step"] == 1, nx3)

    # نقل حصة
    rows = plus.class_rows()
    check("حصتين", len(rows) == 2, rows)
    ok, msg = plus.class_swap(1, "الخميس", 4)
    check("اتنقلت", ok, msg)
    moved = [r for r in plus.class_rows() if int(r["p"]) == 4]
    check("في الخميس ٤", len(moved) == 1 and moved[0]["d"] == plus.day_of_key("الخميس"), moved)

    check("نفس المكان", plus.class_swap(1, "الخميس", 4)[0] is False)
    check("مكان مشغول", plus.class_swap(2, "الخميس", 4)[0] is False)
    check("رقم غلط", plus.class_swap(9, "الخميس", 1)[0] is False)
    check("يوم غلط", plus.class_swap(1, "بكرة", 1)[0] is False)
    check("حصة غلط", plus.class_swap(1, "الخميس", 0)[0] is False)

    # من الأوامر
    out = plus.handle_command("/classnext")
    check("أمر classnext", out and "حصتك الجاية" in out[0], (out or [None])[0])
    out = plus.handle_command("/classswap 1 الأحد 2")
    check("أمر classswap", out and ("اتنقلت" in out[0] or "المكان ده" in out[0]),
          (out or [None])[0])
    out = plus.handle_command("/classswap 1")
    check("classswap ناقص", out and "اكتب" in out[0], (out or [None])[0])

    st = plus.load()
    check("محفوظ", isinstance(st.get("timetable"), list) and st["timetable"], st.get("timetable"))

    h = plus.help_text()
    check("الدليل فيه classnext", "/classnext" in h)
    check("الدليل فيه classswap", "/classswap" in h)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات حصتي-الجاية ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
