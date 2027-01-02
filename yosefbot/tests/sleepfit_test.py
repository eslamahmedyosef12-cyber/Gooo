#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /sleepfit (نومك مقابل هدفك) + /focusfit (تركيزك مقابل هدفك) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-sf-")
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
    t = plus.now_local().date()

    # ---------- ١) مفيش نوم
    st = plus.load()
    b = plus.sleep_fit(7, st)
    check("١ صفر", b["n"] == 0, b)
    check("١ هدف افتراضي", b["goal"] == 7.5, b)
    txt = plus.sleep_fit_text(7, st)
    check("١ العنوان", "نومك مقابل هدفك" in txt, txt[:80])
    check("١ مفيش", "مفيش نوم" in txt, txt)

    # ---------- ٢) نوم مسجل
    st = plus.load()
    st["sleep_goal"] = 7.0
    d1 = (t - dt.timedelta(days=2)).isoformat()
    d2 = (t - dt.timedelta(days=1)).isoformat()
    st.setdefault("sleep", {})[d1] = 8.0
    st.setdefault("sleep", {})[d2] = 5.5
    plus.save(st)
    b = plus.sleep_fit(7, plus.load())
    check("٢ ليلتين", b["n"] == 2, b)
    check("٢ الهدف", b["goal"] == 7.0, b)
    check("٢ المتوسط", abs(b["avg"] - 6.75) < 0.01, b)
    check("٢ كفاية", b["hit"] == 1, b)
    check("٢ ناقص", b["short"] == 1, b)
    check("٢ آخر ليلة", b["last"] == 5.5, b)
    txt = plus.sleep_fit_text(7, plus.load())
    check("٢ المتوسط نص", "6.8" in txt, txt)
    check("٢ الليالي", "ليالي كفاية" in txt, txt)

    # ---------- ٣) نوم قديم بره النافذة
    st = plus.load()
    st.setdefault("sleep", {})[(t - dt.timedelta(days=40)).isoformat()] = 9.0
    plus.save(st)
    b = plus.sleep_fit(7, plus.load())
    check("٣ بره النافذة", b["n"] == 2, b)

    # ---------- ٤) تركيز — مفيش هدف
    st = plus.load()
    st["focus_goal"] = 0
    st["focus_goal_week"] = 0
    plus.save(st)
    txt = plus.focus_fit_text(7, plus.load())
    check("٤ العنوان", "تركيزك مقابل هدفك" in txt, txt[:80])
    check("٤ مفيش هدف", "لسه محددتش هدف" in txt, txt)

    # ---------- ٥) تركيز بهدف
    st = plus.load()
    st["focus_goal"] = 50
    st["focus_goal_week"] = 300
    today_s = t.isoformat()
    yday_s = (t - dt.timedelta(days=1)).isoformat()
    st.setdefault("minutes_by_day", {})[today_s] = 60
    st.setdefault("minutes_by_day", {})[yday_s] = 40
    plus.save(st)
    b = plus.focus_fit(7, plus.load())
    check("٥ أيام", b["days"] == 7, b)
    check("٥ الإجمالي", b["total"] == 100, b)
    check("٥ وصلوا الهدف", b["hit"] == 1, b)
    check("٥ الهدف اليومي", b["goal_day"] == 50, b)
    check("٥ المتوسط", b["avg"] == 14, b)
    txt = plus.focus_fit_text(7, plus.load())
    check("٥ الرقم", "100" in txt, txt)
    check("٥ الأسبوعي", "هدفك الأسبوعي" in txt, txt)
    check("٥ الأيام", "من 7" in txt, txt)

    # ---------- ٦) الأوامر في الهيلب
    blob = repr(getattr(plus, "HELP_GROUPS", ""))
    check("٦ هيلب sleepfit", "/sleepfit" in blob, blob[:60])
    check("٦ هيلب focusfit", "/focusfit" in blob, blob[:60])

    print()
    if FAILS:
        print("فشل %d" % len(FAILS))
        return 1
    print("كله تمام ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
