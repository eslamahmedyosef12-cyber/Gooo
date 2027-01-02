#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examspan (مدى امتحاناتك) + /trackcover (تغطية تسجيلك) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-es-")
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
        {"k": "hadith", "n": "الحديث", "items": [{"t": "الأربعين"}]},
    ])
    t = plus.now_local().date()

    # ---------- ١) مفيش امتحانات
    check("١ فاضي", plus.exam_span_rows(plus.load()) == [], plus.exam_span_rows(plus.load()))
    txt = plus.exam_span_text(plus.load())
    check("١ نص", "مفيش امتحانات مسجلة" in txt, txt)

    # ---------- ٢) امتحانين بمسافة
    st = plus.load()
    st["exams"] = {"fiqh": (t + dt.timedelta(days=2)).isoformat(),
                   "nahw": (t + dt.timedelta(days=9)).isoformat()}
    plus.save(st)
    rows = plus.exam_span_rows(plus.load())
    check("٢ صفين", len(rows) == 2, rows)
    check("٢ الأول فقه", rows[0]["k"] == "fiqh", rows)
    check("٢ مفيش مسافة للأول", rows[0]["gap"] is None, rows)
    check("٢ المسافة ٧", rows[1]["gap"] == 7, rows)
    txt = plus.exam_span_text(plus.load())
    check("٢ نص المسافة", "قبلها بـ7 يوم" in txt, txt)
    check("٢ نص المتوسط", "متوسط المسافة" in txt, txt)
    check("٢ نص أقرب", "أقرب واحد" in txt, txt)

    # ---------- ٣) امتحانات ورا بعض
    st = plus.load()
    st["exams"] = {"fiqh": (t + dt.timedelta(days=1)).isoformat(),
                   "nahw": (t + dt.timedelta(days=2)).isoformat()}
    plus.save(st)
    txt = plus.exam_span_text(plus.load())
    check("٣ نص تحذير", "ورا بعض" in txt, txt)

    # ---------- ٤) امتحان عدّى
    st = plus.load()
    st["exams"] = {"fiqh": (t - dt.timedelta(days=3)).isoformat()}
    plus.save(st)
    rows = plus.exam_span_rows(plus.load())
    check("٤ العدّى موجود", len(rows) == 1 and rows[0]["days"] < 0, rows)
    txt = plus.exam_span_text(plus.load())
    check("٤ نص فات", "فات من 3 يوم" in txt, txt)

    # ---------- ٥) تغطية التسجيل: كله فاضي
    b = plus.track_cover(14, plus.load())
    check("٥ صفر", b["mood"] == 0 and b["sleep"] == 0 and b["focus"] == 0, b)
    check("٥ الأيام", b["total"] == 14, b)
    txt = plus.track_cover_text(14, plus.load())
    check("٥ نص", "تغطية تسجيلك" in txt, txt)
    check("٥ نص أقل", "أقل حاجة بتسجلها" in txt, txt)

    # ---------- ٦) تسجيل كامل النهارده
    st = plus.load()
    st["mood"] = {t.isoformat(): 4}
    st["sleep"] = {t.isoformat(): 7}
    st["sessions_log"] = [{"ts": t.isoformat() + "T10:00:00", "min": 25}]
    st["items"] = {plus.key("fiqh", "الوضوء"): {"done": t.isoformat()}}
    plus.save(st)
    b = plus.track_cover(14, plus.load())
    check("٦ المزاج", b["mood"] == 1, b)
    check("٦ النوم", b["sleep"] == 1, b)
    check("٦ التركيز", b["focus"] == 1, b)
    check("٦ الملفات", b["files"] == 1, b)
    txt = plus.track_cover_text(14, plus.load())
    check("٦ نص النسبة", "(7%)" in txt, txt)

    # ---------- ٧) تغطية كاملة
    st = plus.load()
    st["mood"] = {(t - dt.timedelta(days=i)).isoformat(): 3 for i in range(14)}
    st["sleep"] = {(t - dt.timedelta(days=i)).isoformat(): 7 for i in range(14)}
    st["sessions_log"] = [{"ts": (t - dt.timedelta(days=i)).isoformat() + "T10:00:00",
                           "min": 25} for i in range(14)]
    plus.save(st)
    b = plus.track_cover(14, plus.load())
    check("٧ المزاج كامل", b["mood"] == 14, b)
    txt = plus.track_cover_text(14, plus.load())
    check("٧ نص مغطي", "تسجيلك مغطي معظم الأيام" in txt, txt)

    # ---------- ٨) الأوامر شغالة
    for cmd in ("/examspan", "/trackcover"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, res is not None and isinstance(res[0], str) and res[0], res)
    res = plus.handle_command("/help")
    h = res[0] if res else ""
    for cmd in ("/examspan", "/trackcover"):
        check("الدليل فيه %s" % cmd, cmd in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
