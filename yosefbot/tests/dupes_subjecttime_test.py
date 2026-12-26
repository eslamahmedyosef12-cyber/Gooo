#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: تكرارات /dupes + وقت كل مادة /subjecttime (البوت الخاص).

    python yosefbot/tests/dupes_subjecttime_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-ds-")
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

    # ---------- بيانات نضيفة
    st = plus.load()
    check("نضيف", "مفيش تكرار" in plus.dupes_text(st), plus.dupes_text(st)[:200])
    check("وقت فاضي", "مفيش جلسات" in plus.subject_time_text(st), plus.subject_time_text(st)[:200])

    # ---------- نزرع تكرارات
    st = plus.load()
    st["grades"] = {"fiqh": [
        {"s": 18, "m": 20, "w": 0, "t": "اختبار", "d": day(2)},
        {"s": 18, "m": 20, "w": 0, "t": "اختبار", "d": day(2)},
        {"s": 12, "m": 20, "w": 0, "t": "", "d": day(3)},
    ]}
    st["custom_items"] = {"fiqh": ["الوضوء"]}
    st["misses"] = [
        {"d": day(1), "sid": "fiqh", "why": "نسيان"},
        {"d": day(1), "sid": "fiqh", "why": "نسيان"},
    ]
    st["reminders"] = [
        {"at": "18:30", "t": "فقه", "on": True, "last": ""},
        {"at": "18:30", "t": "فقه", "on": True, "last": ""},
    ]
    st["sessions_log"] = [
        {"ts": day(0) + "T08:00:00", "min": 30, "item": "الوضوء"},
        {"ts": day(1) + "T09:00:00", "min": 20, "item": "الصلاة"},
        {"ts": day(1) + "T20:00:00", "min": 25, "item": "المعادلات"},
        {"ts": day(0) + "T21:00:00", "min": 15, "item": "المعادلات"},
        {"ts": day(0) + "T19:00:00", "min": 20, "item": "المعادلات"},
        {"ts": day(60) + "T08:00:00", "min": 90, "item": "الوضوء"},
    ]
    plus.save(st)

    # ---------- /dupes
    d = plus.dupes_report()
    check("درجة مكررة", len(d["grades"]) == 1 and d["grades"][0]["n"] == 2, d["grades"])
    check("ملف مكرر", len(d["items"]) == 1 and d["items"][0]["t"] == "الوضوء", d["items"])
    check("غلطة مكررة", len(d["misses"]) == 1 and d["misses"][0]["n"] == 2, d["misses"])
    check("تذكير مكرر", len(d["reminders"]) == 1 and d["reminders"][0]["at"] == "18:30",
          d["reminders"])

    txt = plus.dupes_text()
    check("عنوان التكرارات", "تكرارات في بياناتك" in txt, txt[:200])
    check("فيه الدرجات", "درجات متطابقة" in txt and "الفقه" in txt, txt[:400])
    check("فيه الملفات", "ملفات بنفس الاسم" in txt, txt[:600])
    check("فيه الغلطات", "غلطات مكررة" in txt, txt[:800])
    check("فيه التذكيرات", "تذكيرات مكررة" in txt, txt[:900])
    check("فيه الإجمالي", "4" in txt and "تكرار محتمل" in txt, txt[-200:])

    # ---------- /subjecttime
    rows = plus.subject_time_rows(None, 60)
    by = {r["sid"]: r for r in rows}
    check("مادتين", set(by) == {"fiqh", "alg"}, list(by))
    check("الفقه صبح", by["fiqh"]["slot"] == "الصبح" and by["fiqh"]["total"] == 50, by["fiqh"])
    check("الجبر ليل", by["alg"]["slot"] == "بالليل" and by["alg"]["total"] == 60, by["alg"])
    check("الجلسة القديمة مستبعدة", by["fiqh"]["sessions"] == 2, by["fiqh"])

    stxt = plus.subject_time_text()
    check("عنوان وقت المواد", "وقت كل مادة" in stxt, stxt[:200])
    check("فيه الفقه", "الفقه" in stxt and "الصبح" in stxt, stxt[:400])
    check("فيه الجبر", "الجبر" in stxt, stxt[:500])
    check("فيه أغلب", "أغلب موادك" in stxt, stxt[:700])

    # ---------- من الأوامر
    out = plus.handle_command("/dupes")
    check("أمر dupes", out and "تكرارات في بياناتك" in out[0], (out or [None])[0])
    out = plus.handle_command("/تكراراتي")
    check("العربي تكراراتي", out and "تكرارات في بياناتك" in out[0], (out or [None])[0])
    out = plus.handle_command("/subjecttime")
    check("أمر subjecttime", out and "وقت كل مادة" in out[0], (out or [None])[0])
    out = plus.handle_command("/وقت_كل_مادة")
    check("العربي وقت كل مادة", out and "وقت كل مادة" in out[0], (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه dupes", "/dupes" in h, "")
    check("الدليل فيه subjecttime", "/subjecttime" in h, "")
    check("مفيش تكرار dupes", h.count("/dupes") == 1, h.count("/dupes"))

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات التكرارات ووقت المواد ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
