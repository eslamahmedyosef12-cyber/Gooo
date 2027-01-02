#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examfit (يكفي قبل كل امتحان؟) + /distractionfix (خطة المشتتات) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-ef-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}, {"t": "الصلاة"}, {"t": "الزكاة"}]},
        {"k": "nahw", "n": "النحو", "items": [{"t": "المرفوعات"}]},
    ])
    t = plus.now_local().date()

    # ---------- ١) مفيش امتحانات
    check("١ فاضي", plus.exam_fit_rows(30, plus.load()) == [], plus.exam_fit_rows(30, plus.load()))
    txt = plus.exam_fit_text(30, plus.load())
    check("١ نص", "مفيش امتحانات مسجلة" in txt, txt)

    # ---------- ٢) امتحان بعد ٣ أيام وفاضل ملفات
    st = plus.load()
    st["exams"] = {"fiqh": (t + dt.timedelta(days=3)).isoformat()}
    plus.save(st)
    rows = plus.exam_fit_rows(30, plus.load())
    check("٢ صف واحد", len(rows) == 1, rows)
    check("٢ المادة", rows[0]["k"] == "fiqh", rows)
    check("٢ الأيام", rows[0]["days"] == 3, rows)
    check("٢ الملفات", rows[0]["files"] == 3, rows)
    check("٢ في اليوم", rows[0]["per_day"] == 1, rows)
    txt = plus.exam_fit_text(30, plus.load())
    check("٢ نص", "فاضل 3 ملف" in txt, txt)
    check("٢ نص في اليوم", "<b>1</b> في اليوم" in txt, txt)

    # ---------- ٣) امتحان قريب أوي = حمل عالي
    st = plus.load()
    st["exams"] = {"fiqh": (t + dt.timedelta(days=1)).isoformat()}
    plus.save(st)
    rows = plus.exam_fit_rows(30, plus.load())
    check("٣ في اليوم", rows[0]["per_day"] == 3, rows)
    txt = plus.exam_fit_text(30, plus.load())
    check("٣ نص عالي", "الرقم عالي" in txt, txt)
    check("٣ أتقل مادة", "أتقل مادة" in txt, txt)

    # ---------- ٤) امتحان بعيد بره النافذة
    st = plus.load()
    st["exams"] = {"fiqh": (t + dt.timedelta(days=40)).isoformat()}
    plus.save(st)
    check("٤ بره النافذة", plus.exam_fit_rows(30, plus.load()) == [],
          plus.exam_fit_rows(30, plus.load()))

    # ---------- ٥) امتحان خلص + مادة خلصت
    st = plus.load()
    st["exams"] = {"nahw": (t + dt.timedelta(days=5)).isoformat(),
                   "fiqh": (t - dt.timedelta(days=1)).isoformat()}
    st["items"] = {plus.key("nahw", "المرفوعات"): {"done": t.isoformat()}}
    plus.save(st)
    rows = plus.exam_fit_rows(30, plus.load())
    check("٥ العدّى اتشال", all(r["k"] != "fiqh" for r in rows), rows)
    check("٥ صف واحد", len(rows) == 1, rows)
    check("٥ خلصت", rows[0]["files"] == 0, rows)
    txt = plus.exam_fit_text(30, plus.load())
    check("٥ نص خلصت", "كل الملفات خلصت" in txt, txt)

    # ---------- ٦) المشتتات: مفيش تسجيل
    b = plus.distraction_fix(14, plus.load())
    check("٦ صفر", b["count"] == 0 and b["total"] == 0, b)
    txt = plus.distraction_fix_text(14, plus.load())
    check("٦ نص", "مفيش مشتتات مسجلة" in txt, txt)

    # ---------- ٧) مشتتات مسجلة
    st = plus.load()
    st["distractions"] = [
        {"d": t.isoformat(), "t": t.isoformat() + "T21:10:00", "w": "تيك توك", "m": 25},
        {"d": (t - dt.timedelta(days=1)).isoformat(),
         "t": (t - dt.timedelta(days=1)).isoformat() + "T21:40:00", "w": "تيك توك", "m": 20},
        {"d": (t - dt.timedelta(days=2)).isoformat(),
         "t": (t - dt.timedelta(days=2)).isoformat() + "T15:05:00", "w": "يوتيوب", "m": 10},
    ]
    plus.save(st)
    b = plus.distraction_fix(14, plus.load())
    check("٧ العدد", b["count"] == 3, b)
    check("٧ الدقايق", b["total"] == 55, b)
    check("٧ السبب", b["reason"] == "تيك توك", b)
    check("٧ دقايق السبب", b["reason_min"] == 45, b)
    check("٧ الساعة", b["hour"]["h"] == 21, b)
    check("٧ الساعة دقايق", b["hour"]["m"] == 45, b)
    check("٧ اليوم", b["day"]["date"] in (t.isoformat(),
                                          (t - dt.timedelta(days=1)).isoformat()), b)
    txt = plus.distraction_fix_text(14, plus.load())
    check("٧ نص السبب", "تيك توك" in txt, txt)
    check("٧ نص الساعة", "من <b>21:00</b>" in txt, txt)
    check("٧ نص الخطة", "خطتك:" in txt, txt)

    # ---------- ٨) مشتت قديم بره النافذة
    st = plus.load()
    st["distractions"] = [
        {"d": (t - dt.timedelta(days=30)).isoformat(),
         "t": (t - dt.timedelta(days=30)).isoformat() + "T10:00:00", "w": "فيسبوك", "m": 40},
    ]
    plus.save(st)
    b = plus.distraction_fix(14, plus.load())
    check("٨ بره النافذة", b["count"] == 0, b)

    # ---------- ٩) الأوامر شغالة
    for cmd in ("/examfit", "/distractionfix"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, res is not None and isinstance(res[0], str) and res[0], res)
    res = plus.handle_command("/help")
    h = res[0] if res else ""
    for cmd in ("/examfit", "/distractionfix"):
        check("الدليل فيه %s" % cmd, cmd in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
