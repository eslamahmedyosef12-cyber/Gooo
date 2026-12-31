#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار تقرير الشهر وبحث الملاحظات (البوت الخاص).

    python yosefbot/tests/month_search_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-month-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس ١"}, {"t": "درس ٢"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس ١"}]},
    ])

    # تقرير الشهر
    m = plus.month_stats()
    check("الشهر الحالي", m["prefix"] == plus.now_local().date().strftime("%Y-%m"), m["prefix"])
    check("فاضي في الأول", m["done"] == 0 and m["minutes"] == 0, m)
    plus.mark("fiqh", "درس ١")
    plus.mark("alg", "درس ١")
    st = plus.load()
    _today = plus.now_local().date()
    _prev = _today - dt.timedelta(days=1)
    st["minutes_by_day"] = {_today.isoformat(): 40}
    _exp_min, _exp_days = 40, 1
    if _prev.month == _today.month:
        st["minutes_by_day"][_prev.isoformat()] = 20
        _exp_min, _exp_days = 60, 2
    plus.save(st)
    m = plus.month_stats()
    check("ملفات الشهر", m["done"] == 2, m["done"])
    check("دقايق الشهر", m["minutes"] == _exp_min, m["minutes"])
    check("أيام النشاط", m["active_days"] == _exp_days, m["active_days"])
    check("أكتر المواد", m["by_subject"].get("fiqh") == 1 and m["by_subject"].get("alg") == 1,
          m["by_subject"])
    text = plus.month_text()
    check("نص التقرير", "تقرير" in text and str(_exp_min) in text, text[:100])
    check("نص فيه المواد", "الفقه" in text, text)
    check("نص فيه الإجمالي", "الإجمالي" in text, text)

    # بحث الملاحظات
    plus.add_note("fiqh", "درس ١", "الفرائض والعصبة مهمين جدا")
    plus.add_note("alg", "درس ١", "المعادلات التربيعية محتاجة مراجعة")
    plus.add_quick_note("fiqh", "راجع باب المواريث")
    rows = plus.search_notes("الفرائض")
    check("بحث لقى نتيجة", len(rows) == 1 and rows[0]["sid"] == "fiqh", rows)
    check("البحث مش حساس للحالة", len(plus.search_notes("الفرائض".lower())) == 1)
    rows = plus.search_notes("مراجعة")
    check("بحث في أكتر من مادة", len(rows) >= 1, rows)
    check("بحث فاضي = مفيش نتايج", plus.search_notes("") == [])
    check("كلمة مش موجودة", plus.search_notes("كيميا") == [])
    text = plus.notes_search_text("الفرائض")
    check("نص البحث", "بحث في الملاحظات" in text and "الفرائض" in text, text[:100])
    check("نتايج فاضية ليها رسالة", "مفيش ملاحظات" in plus.notes_search_text("كيميا"))

    res = plus.handle_command("/month")
    check("أمر /month", res is not None and "تقرير" in res[0], res[0][:40] if res else None)
    res = plus.handle_command("/nfind الفرائض")
    check("أمر /nfind", res is not None and "الفرائض" in res[0], res[0][:40] if res else None)
    res = plus.handle_callback("p:month")
    check("زر تقرير الشهر", res is not None and "تقرير" in res[0], res[0][:40] if res else None)
    res = plus.handle_callback("p:notesearch")
    check("زر بحث الملاحظات", res is not None and "/nfind" in res[0], res[0][:40] if res else None)
    datas = [b["callback_data"] for row in plus.menu_rows() for b in row]
    check("القائمة فيها تقرير الشهر", "p:month" in datas, datas)
    check("القائمة فيها بحث الملاحظات", "p:notesearch" in datas, datas)

    print("\n%d فشل" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
