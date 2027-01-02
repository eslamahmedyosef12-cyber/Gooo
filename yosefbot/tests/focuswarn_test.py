#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /focuswarn (تنبيه التركيز) + /targetboard (لوحة الأهداف) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-fw-")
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

    # ---------- ١) مفيش تركيز خالص
    b = plus.focus_warn(plus.load())
    check("١ صفر", b["today"] == 0, b)
    txt = plus.focus_warn_text(plus.load())
    check("١ نص", "لسه ما سجلتش جلسة" in txt, txt)
    check("١ أمر", "/focus" in txt, txt)

    # ---------- ٢) تركيز النهارده
    st = plus.load()
    st.setdefault("minutes_by_day", {})[t.isoformat()] = 30
    plus.save(st)
    b = plus.focus_warn(plus.load())
    check("٢ الدقايق", b["today"] == 30, b)
    txt = plus.focus_warn_text(plus.load())
    check("٢ نص", "سجلت <b>30</b> دقيقة" in txt, txt)

    # ---------- ٣) هدف التركيز
    st = plus.load()
    st["focus_goal"] = 60
    plus.save(st)
    txt = plus.focus_warn_text(plus.load())
    check("٣ نص فاضل", "فاضل <b>30</b>" in txt, txt)

    # ---------- ٤) النهارده فاضي وآخر يوم قديم
    st = plus.load()
    st["minutes_by_day"] = {(t - dt.timedelta(days=2)).isoformat(): 45}
    plus.save(st)
    b = plus.focus_warn(plus.load())
    check("٤ النهارده صفر", b["today"] == 0, b)
    check("٤ آخر يوم", b["last_day"] == (t - dt.timedelta(days=2)).isoformat(), b)
    txt = plus.focus_warn_text(plus.load())
    check("٤ نص آخر يوم", "آخر يوم" in txt, txt)

    # ---------- ٥) لوحة الأهداف فاضية
    check("٥ فاضي", plus.target_board(plus.load()) == [], plus.target_board(plus.load()))
    check("٥ نص", "مفيش أهداف متحددة" in plus.target_board_text(plus.load()),
          plus.target_board_text(plus.load()))

    # ---------- ٦) لوحة الأهداف بأرقام
    plus.set_target("fiqh", 90, plus.load())
    plus.add_grade("fiqh", "14/20", "اختبار", plus.load())
    plus.set_target("nahw", 70, plus.load())
    plus.add_grade("nahw", "16/20", "اختبار", plus.load())
    rows = plus.target_board(plus.load())
    check("٦ صفين", len(rows) == 2, rows)
    check("٦ الأول الأبعد", rows and rows[0]["k"] == "fiqh", rows)
    fiqh = [r for r in rows if r["k"] == "fiqh"][0]
    check("٦ الهدف", fiqh["target"] == 90, fiqh)
    check("٦ الحالي", fiqh["cur"] == 70, fiqh)
    txt = plus.target_board_text(plus.load())
    check("٦ نص", "لوحة الأهداف" in txt, txt)
    check("٦ نص ناقص", "ناقص 20" in txt, txt)
    check("٦ نص فوق", "فوق الهدف" in txt, txt)

    # ---------- ٧) الأوامر متسجلة
    for cmd in ("/focuswarn", "/targetboard"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, res is not None and isinstance(res[0], str) and res[0], res)
    res = plus.handle_command("/help")
    h = res[0] if res else ""
    for cmd in ("/focuswarn", "/targetboard"):
        check("الدليل فيه %s" % cmd, cmd in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
