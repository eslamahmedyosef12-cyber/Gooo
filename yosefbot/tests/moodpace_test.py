#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /moodpace (تقلب مزاجك) + /examvariance (تقلب نتايجك) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-mp-")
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

    # ---------- ١) مفيش مزاج
    b = plus.mood_pace(60, plus.load())
    check("١ صفر", b["n"] == 0 and b["avg"] is None, b)
    txt = plus.mood_pace_text(60, plus.load())
    check("١ نص", "محتاج تسجل مزاجك" in txt, txt)

    # ---------- ٢) أيام ورا بعض بمزاج متقلب
    st = plus.load()
    st["mood"] = {(t - dt.timedelta(days=2)).isoformat(): 2,
                  (t - dt.timedelta(days=1)).isoformat(): 5,
                  t.isoformat(): 4}
    plus.save(st)
    b = plus.mood_pace(60, plus.load())
    check("٢ الأيام", b["n"] == 3, b)
    check("٢ المتوسط", b["avg"] == 2.0, b)
    check("٢ الأكبر", b["max"] == 3, b)
    check("٢ طلوع", b["up"] == 1, b)
    check("٢ نزول", b["down"] == 1, b)
    check("٢ أسوأ يوم", b["worst"]["diff"] == 3, b)
    txt = plus.mood_pace_text(60, plus.load())
    check("٢ نص", "تقلب مزاجك" in txt, txt)
    check("٢ نص المتوسط", "متوسط التغير اليومي" in txt, txt)
    check("٢ نص تحذير", "بيتقلب كتير" in txt, txt)

    # ---------- ٣) مزاج ثابت
    st = plus.load()
    st["mood"] = {(t - dt.timedelta(days=i)).isoformat(): 3 for i in range(6)}
    plus.save(st)
    b = plus.mood_pace(60, plus.load())
    check("٣ متوسط صفر", b["avg"] == 0, b)
    txt = plus.mood_pace_text(60, plus.load())
    check("٣ نص ثابت", "مزاجك ثابت" in txt, txt)

    # ---------- ٤) أيام مش ورا بعض
    st = plus.load()
    st["mood"] = {(t - dt.timedelta(days=10)).isoformat(): 2,
                  (t - dt.timedelta(days=5)).isoformat(): 5,
                  t.isoformat(): 3}
    plus.save(st)
    b = plus.mood_pace(60, plus.load())
    check("٤ مفيش تقلب", b["avg"] is None, b)
    txt = plus.mood_pace_text(60, plus.load())
    check("٤ نص مش ورا بعض", "مش ورا بعض" in txt, txt)

    # ---------- ٥) تقلب النتايج: مفيش
    check("٥ فاضي", plus.exam_variance_rows(plus.load()) == [],
          plus.exam_variance_rows(plus.load()))
    txt = plus.exam_variance_text(plus.load())
    check("٥ نص", "محتاج امتحانين" in txt, txt)

    # ---------- ٦) مادة بنتايج متقلبة
    st = plus.load()
    st["exam_results"] = {"fiqh": [{"d": (t - dt.timedelta(days=20)).isoformat(), "s": 10, "m": 20},
                                   {"d": t.isoformat(), "s": 19, "m": 20}]}
    plus.save(st)
    rows = plus.exam_variance_rows(plus.load())
    check("٦ صف واحد", len(rows) == 1, rows)
    check("٦ العدد", rows[0]["count"] == 2, rows)
    check("٦ الأعلى", rows[0]["best"] == 95.0, rows)
    check("٦ الأقل", rows[0]["worst"] == 50.0, rows)
    check("٦ الفرق", rows[0]["spread"] == 45.0, rows)
    txt = plus.exam_variance_text(plus.load())
    check("٦ نص", "تقلب نتايجك" in txt, txt)
    check("٦ نص تحذير", "بتتقلب" in txt, txt)

    # ---------- ٧) مادة ثابتة
    st = plus.load()
    st["exam_results"] = {"nahw": [{"d": t.isoformat(), "s": 16, "m": 20},
                                   {"d": (t - dt.timedelta(days=10)).isoformat(),
                                    "s": 17, "m": 20}]}
    plus.save(st)
    txt = plus.exam_variance_text(plus.load())
    check("٧ نص ثابت", "ثابتة نسبيًا" in txt, txt)

    # ---------- ٨) امتحان واحد مش محسوب
    st = plus.load()
    st["exam_results"] = {"fiqh": [{"d": t.isoformat(), "s": 18, "m": 20}]}
    plus.save(st)
    check("٨ امتحان واحد", plus.exam_variance_rows(plus.load()) == [],
          plus.exam_variance_rows(plus.load()))

    # ---------- ٩) الأوامر شغالة
    for cmd in ("/moodpace", "/examvariance"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, res is not None and isinstance(res[0], str) and res[0], res)
    res = plus.handle_command("/help")
    h = res[0] if res else ""
    for cmd in ("/moodpace", "/examvariance"):
        check("الدليل فيه %s" % cmd, cmd in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
