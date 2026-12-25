#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: إمتى بتتشتت /distracttime + تشيك ليست الامتحان /examtopics (البوت الخاص).

    python yosefbot/tests/distracttime_examtopics_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-dt-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس %d" % i} for i in range(1, 4)]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس %d" % i} for i in range(1, 3)]},
    ])
    st = plus.load()
    td = plus.now_local().date()

    check("من غير مشتتات", "مفيش مشتتات" in plus.distract_hour_text(30, st),
          plus.distract_hour_text(30, st)[:200])

    st["distractions"] = [
        {"d": td.isoformat(), "t": "%sT22:30:00" % td.isoformat(), "w": "الموبايل", "m": 10},
        {"d": td.isoformat(), "t": "%sT22:10:00" % td.isoformat(), "w": "يوتيوب", "m": 20},
        {"d": td.isoformat(), "t": "%sT09:15:00" % td.isoformat(), "w": "كلام", "m": 5},
    ]
    plus.save(st)
    st = plus.load()

    d = plus.distract_hours(30, st)
    check("٣ مشتتات", d["total"] == 3, d["total"])
    check("٣٥ دقيقة", d["minutes"] == 35, d["minutes"])
    hours = {r["h"]: r for r in d["rows"]}
    check("ساعة ٢٢ فيها ٢", hours.get(22, {}).get("n") == 2, d["rows"])
    check("ساعة ٩ فيها ١", hours.get(9, {}).get("n") == 1, d["rows"])
    check("دقايق ساعة ٢٢ = ٣٠", hours.get(22, {}).get("m") == 30, d["rows"])

    txt = plus.distract_hour_text(30, st)
    check("النص فيه أخطر ساعة", "أخطر ساعة" in txt, txt[:400])
    check("النص فيه ساعة ٢٢", "22 بالليل" in txt, txt[:400])

    # ---------- تشيك ليست الامتحان
    txt = plus.exam_topics_text(None, st)
    check("من غير امتحانات", "مفيش امتحانات" in txt, txt[:200])

    st["exams"] = {"fiqh": (td + dt.timedelta(days=5)).isoformat(),
                   "alg": (td + dt.timedelta(days=20)).isoformat()}
    st["topics"] = {"fiqh": {"الوضوء": {"c": 2, "d": td.isoformat()},
                             "الصلاة": {"c": 4, "d": td.isoformat()}},
                    "alg": {"المعادلات": {"c": 5, "d": td.isoformat()}}}
    st["mistake_bank"] = [{"d": td.isoformat(), "sid": "fiqh", "what": "نسيت الترتيب",
                           "why": "", "fixed": ""}]
    st["items"] = {"fiqh::درس 1": {"done": td.isoformat()},
                   "fiqh::درس 2": {}, "alg::درس 1": {}}
    plus.save(st)
    st = plus.load()

    d = plus.exam_topics(None, st)
    check("أقرب امتحان الفقه", d and d["sid"] == "fiqh", d and d["sid"])
    check("فاضل ٥ أيام", d and d["days"] == 5, d and d["days"])
    check("موضوع ضعيف واحد", d and len(d["topics"]) == 1, d and d["topics"])
    check("غلطة واحدة", d and len(d["misses"]) == 1, d and d["misses"])
    check("ملف واحد باقي", d and d["left"] == 1, d and d["left"])

    txt = plus.exam_topics_text(None, st)
    check("النص فيه الفقه", "الفقه" in txt, txt[:300])
    check("النص فيه فاضل ٥", "فاضل 5 يوم" in txt, txt[:300])
    check("النص فيه الوضوء", "الوضوء" in txt, txt[:500])
    check("النص فيه الغلطة", "الترتيب" in txt, txt[:600])

    d2 = plus.exam_topics("alg", st)
    check("مادة محددة", d2 and d2["sid"] == "alg", d2 and d2["sid"])
    check("الجبر مفيش ضعيف", d2 and len(d2["topics"]) == 0, d2 and d2["topics"])

    check("مادة مش موجودة", plus.exam_topics("nope", st) is None, plus.exam_topics("nope", st))
    txt = plus.exam_topics_text("nope", st)
    check("نص مادة غلط", "مفيش امتحان مسجل" in txt, txt[:200])

    st["exams"] = {}
    st["items"] = {}
    st["topics"] = {}
    st["mistake_bank"] = []
    plus.save(st)
    st = plus.load()
    txt = plus.exam_topics_text("fiqh", st)
    check("فقه من غير امتحان", "من غير تاريخ" in txt, txt[:300])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات المشتتات وتشيك ليست الامتحان ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
