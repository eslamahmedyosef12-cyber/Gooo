#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /minutesfile (ملف الدقايق) + /gradespack (حزمة الدرجات) — يوسف بوت."""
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}, {"t": "الصلاة"}]},
        {"k": "nahw", "n": "النحو", "items": [{"t": "المرفوعات"}]},
    ])
    t = plus.now_local().date()

    # ---------- ١) ملف دقايق فاضي
    txt = plus.minutes_slip_text(plus.load())
    check("١ العنوان", "دقايق التركيز" in txt, txt)
    check("١ الإجمالي", "الإجمالي: 0 دقيقة" in txt, txt)
    check("١ ١٤ يوم", "آخر 14 يوم" in txt, txt)

    # ---------- ٢) ملف دقايق فيه أرقام
    st = plus.load()
    st.setdefault("minutes_by_day", {})
    st["minutes_by_day"][t.isoformat()] = 45
    st["minutes_by_day"][(t - dt.timedelta(days=1)).isoformat()] = 15
    plus.save(st)
    txt = plus.minutes_slip_text(plus.load(), days=7)
    check("٢ الإجمالي", "الإجمالي: 60 دقيقة" in txt, txt)
    check("٢ المتوسط", "المتوسط اليومي: 9 دقيقة" in txt, txt)
    check("٢ أحسن يوم", "أحسن يوم: %s (45 دقيقة)" % t.isoformat() in txt, txt)

    # ---------- ٣) حزمة الدرجات فاضية
    check("٣ فاضي", plus.grades_pack_rows(plus.load()) == [], plus.grades_pack_rows(plus.load()))
    check("٣ نص", "مفيش درجات مسجلة" in plus.grades_pack_text(plus.load()),
          plus.grades_pack_text(plus.load()))

    # ---------- ٤) حزمة الدرجات بأرقام
    plus.set_target("fiqh", 90, plus.load())
    plus.add_grade("fiqh", "14/20", "اختبار 1", plus.load())
    plus.add_grade("fiqh", "17/20", "اختبار 2", plus.load())
    plus.add_grade("nahw", "20/20", "اختبار", plus.load())
    rows = plus.grades_pack_rows(plus.load())
    check("٤ مادتين", len(rows) == 2, rows)
    fiqh = [r for r in rows if r["k"] == "fiqh"][0]
    check("٤ آخر درجة", fiqh["last"] == 85, fiqh)
    check("٤ الاتجاه", fiqh["trend"] == 15, fiqh)
    check("٤ الهدف", fiqh["target"] == 90, fiqh)
    check("٤ العدد", fiqh["count"] == 2, fiqh)
    txt = plus.grades_pack_text(plus.load())
    check("٤ نص", "حزمة الدرجات" in txt, txt)
    check("٤ نص الاتجاه", "↑15" in txt, txt)
    check("٤ نص أبعد", "أبعد مادة عن هدفها" in txt, txt)

    # ---------- ٥) الأوامر متسجلة
    for cmd in ("/minutesfile", "/gradespack"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, res is not None and isinstance(res[0], str) and res[0], res)
    res = plus.handle_command("/help")
    h = res[0] if res else ""
    for cmd in ("/minutesfile", "/gradespack"):
        check("الدليل فيه %s" % cmd, cmd in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
