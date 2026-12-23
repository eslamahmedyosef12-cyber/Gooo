#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار سجل التركيز والأرشيف في البوت الخاص.

    python yosefbot/tests/log_archive_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-log-")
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
        {"k": "fiqh", "t": "الفقه", "items": [{"t": "درس ١"}, {"t": "درس ٢"}]},
        {"k": "alg", "t": "الجبر", "items": [{"t": "درس ١"}]},
    ])

    # سجل التركيز
    txt = plus.focus_log_text()
    check("سجل فاضي في الأول", "سجل التركيز" in txt and "0 دقيقة" in txt, txt[:50])
    plus.focus_start(25)
    minutes = plus.focus_finish()
    check("جلسة اتسجلت", minutes == 25, minutes)
    st = plus.load()
    check("عدد الجلسات اتزاد", int(st.get("focus_sessions") or 0) == 1, st.get("focus_sessions"))
    check("الدقايق اتسجلت", int(st.get("minutes") or 0) == 25, st.get("minutes"))
    plus.focus_start(45)
    plus.focus_finish()
    txt = plus.focus_log_text()
    check("السجل فيه الإجمالي", "70" in txt, txt[:80])
    check("السجل فيه عدد الجلسات", "2 جلسة" in txt, txt[-120:])
    check("متوسط الجلسة", "35" in txt, txt)
    check("رسم الأيام موجود", "آخر ٧ أيام" in txt, txt[-80:])

    # الأرشيف
    check("أرشيف فاضي", "مفيش حاجة" in plus.archive_text(), plus.archive_text()[:40])
    plus.mark("fiqh", "درس ١")
    plus.mark("alg", "درس ١")
    plus.mark("fiqh", "درس ٢")
    rows = plus.archive_rows()
    check("الأرشيف فيه ٣ عناصر", len(rows) == 3, len(rows))
    check("الأرشيف مرتب بالأحدث", rows[0][0] >= rows[-1][0], rows[:2])
    txt = plus.archive_text()
    check("نص الأرشيف", "أرشيفي" in txt and "3 عنصر" in txt, txt[:60])
    check("أسماء المواد في الأرشيف", "الفقه" in txt, txt[:120])
    plus.toggle_saved("fiqh", "درس ١")
    check("الحفظ مش بيأثر على الأرشيف", len(plus.archive_rows()) == 3)

    # الأزرار والأوامر
    res = plus.handle_callback("p:focuslog")
    check("زر سجل التركيز", res is not None and "سجل التركيز" in res[0], res[0][:40] if res else None)
    res = plus.handle_callback("p:archive")
    check("زر الأرشيف", res is not None and "أرشيفي" in res[0], res[0][:40] if res else None)
    res = plus.handle_command("/focuslog")
    check("أمر /focuslog", res is not None and "سجل" in res[0], res[0][:40] if res else None)
    res = plus.handle_command("/archive")
    check("أمر /archive", res is not None and "أرشيفي" in res[0], res[0][:40] if res else None)
    datas = [b["callback_data"] for row in plus.menu_rows() for b in row]
    check("القائمة فيها سجل التركيز", "p:focuslog" in datas, datas)
    check("القائمة فيها الأرشيف", "p:archive" in datas, datas)

    print("\n%d فشل" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
