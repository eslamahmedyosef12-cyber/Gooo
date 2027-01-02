#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /sleepeffect (نومك وأثره) + /examsleep (نومك قبل الامتحان) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-se-")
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
        {"k": "nahw", "n": "النحو", "items": [{"t": "المرفوعات"}]},
    ])
    t = plus.now_local().date()

    # ---------- ١) مفيش بيانات
    b = plus.sleep_effect(30, plus.load())
    check("١ صفر", b["n"] == 0, b)
    txt = plus.sleep_effect_text(30, plus.load())
    check("١ العنوان", "نومك وأثره" in txt, txt[:80])
    check("١ محتاج ليلتين", "ليلتين" in txt, txt)

    # ---------- ٢) ليلة وحدة مش كفاية
    st = plus.load()
    st.setdefault("sleep", {})[(t - dt.timedelta(days=2)).isoformat()] = 8.0
    st.setdefault("minutes_by_day", {})[(t - dt.timedelta(days=1)).isoformat()] = 60
    plus.save(st)
    b = plus.sleep_effect(30, plus.load())
    check("٢ ليلة", b["n"] == 1, b)
    txt = plus.sleep_effect_text(30, plus.load())
    check("٢ محتاج ليلتين", "ليلتين" in txt, txt)

    # ---------- ٣) نوم كفاية مقابل ناقص
    st = plus.load()
    st["sleep_goal"] = 7.0
    st["sleep"][(t - dt.timedelta(days=4)).isoformat()] = 8.5
    st["minutes_by_day"][(t - dt.timedelta(days=3)).isoformat()] = 90
    st["sleep"][(t - dt.timedelta(days=6)).isoformat()] = 5.0
    st["minutes_by_day"][(t - dt.timedelta(days=5)).isoformat()] = 20
    plus.save(st)
    b = plus.sleep_effect(30, plus.load())
    check("٣ ثلاث ليالي", b["n"] == 3, b)
    check("٣ كفاية", b["good"] == 2, b)
    check("٣ ناقص", b["short"] == 1, b)
    check("٣ متوسط الكفاية", abs(b["good_avg"] - 75.0) < 0.01, b)
    check("٣ متوسط الناقص", abs(b["short_avg"] - 20.0) < 0.01, b)
    txt = plus.sleep_effect_text(30, plus.load())
    check("٣ الفرق", "بيفرق" in txt, txt)
    check("٣ الأرقام", "75" in txt and "20" in txt, txt)

    # ---------- ٤) نوم من غير مذاكرة بكرة
    st = plus.load()
    st["sleep"][(t - dt.timedelta(days=8)).isoformat()] = 9.0
    plus.save(st)
    b = plus.sleep_effect(30, plus.load())
    check("٤ مش محسوبة", b["n"] == 3, b)

    # ---------- ٥) نوم قبل الامتحان — مفيش
    rows = plus.exam_sleep_rows(plus.load())
    check("٥ فاضي", rows == [], rows)
    txt = plus.exam_sleep_text(plus.load())
    check("٥ العنوان", "نومك قبل الامتحان" in txt, txt[:80])
    check("٥ مفيش", "مفيش امتحان" in txt, txt)

    # ---------- ٦) امتحانات بنوم
    d1 = t - dt.timedelta(days=10)
    d2 = t - dt.timedelta(days=4)
    st = plus.load()
    st.setdefault("exam_results", {})["fiqh"] = [
        {"d": d1.isoformat(), "s": 14, "m": 20},
        {"d": d2.isoformat(), "s": 19, "m": 20},
    ]
    st["sleep"][(d1 - dt.timedelta(days=1)).isoformat()] = 5.5
    st["sleep"][(d2 - dt.timedelta(days=1)).isoformat()] = 8.0
    plus.save(st)
    rows = plus.exam_sleep_rows(plus.load())
    check("٦ صفين", len(rows) == 2, rows)
    check("٦ ترتيب", rows[0]["d"] < rows[1]["d"], rows)
    check("٦ نسبة أولى", abs(rows[0]["pct"] - 70.0) < 0.01, rows[0])
    check("٦ نوم تانية", rows[1]["h"] == 8.0, rows[1])
    check("٦ الاسم", rows[0]["n"] == "الفقه", rows[0])
    txt = plus.exam_sleep_text(plus.load())
    check("٦ كفاية", "نوم كفاية" in txt, txt)
    check("٦ ناقص", "نوم ناقص" in txt, txt)
    check("٦ الفرق", "الفرق" in txt, txt)

    # ---------- ٧) الهيلب
    blob = repr(getattr(plus, "HELP_GROUPS", ""))
    check("٧ هيلب sleepeffect", "/sleepeffect" in blob, "")
    check("٧ هيلب examsleep", "/examsleep" in blob, "")

    print()
    if FAILS:
        print("فشل %d" % len(FAILS))
        return 1
    print("كله تمام ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
