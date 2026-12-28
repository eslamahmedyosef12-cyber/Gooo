#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: حصيلة يومك /dayend + تحضير خطة النهارده /planprep (البوت الخاص).

    python yosefbot/tests/dayend_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-de-")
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
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}]},
    ])

    # فاضي
    d = plus.day_end_rows()
    check("مفيش ملفات", d["files"] == [], d)
    check("مفيش دقايق", d["minutes"] == 0, d)
    t = plus.day_end_text()
    check("فيه العنوان", "حصيلة النهارده" in t, t[:200])
    check("بيقول مفيش", "لسه مفيش حاجة" in t, t[:300])

    # نشاط
    st = plus.load()
    st["items"]["fiqh::الوضوء"] = {"done": plus.today() + " 20:00:00", "reviews": 0,
                                   "next": "", "saved": False}
    st["minutes_by_day"] = {plus.today(): 40}
    st["sessions_log"] = [{"ts": plus.today() + " 19:00:00", "min": 25}]
    plus.save(st)
    plus.doubt_add("fiqh", "إزاي أحسب نصيب الأم؟")
    plus.doubt_done(1)
    plus.tnote_add("fiqh", "ركز على السهو")
    plus.book_add("fiqh", "الفقه الميسر", 100)
    plus.book_set_page(1, 12)

    st = plus.load()
    st["mistake_bank"] = [{"d": "2026-12-01", "sid": "fiqh", "what": "نسيت الترتيب",
                           "fixed": plus.today()}]
    plus.save(st)

    d = plus.day_end_rows()
    check("ملف واحد", len(d["files"]) == 1, d)
    check("٤٠ دقيقة", d["minutes"] == 40, d)
    check("جلسة واحدة", d["sessions"] == 1, d)
    check("سؤال مقفول", d["doubts"] == 1, d)
    check("غلطة متصلحة", d["fixed"] == 1, d)
    check("ملاحظة مدرس", d["tnotes"] == 1, d)
    check("١٢ صفحة", d["pages"] == 12, d)

    t = plus.day_end_text()
    check("فيه الملفات", "ملفات خلصتها" in t, t[:400])
    check("فيه الدقايق", "40" in t, t[:500])
    check("فيه الصفحات", "12" in t, t[:600])
    check("فيه الغلطات", "غلطات صلحتها" in t, t[:700])
    check("فيه السلسلة", "السلسلة" in t, t[:800])

    # حصة بكرة
    import datetime as dt
    tom = plus.now_local().date() + dt.timedelta(days=1)
    plus.class_add(plus.DAY_AR[tom.weekday()], 2, "fiqh")
    t = plus.day_end_text()
    check("فيه أول حصة", "أول حصة" in t, t[:900])
    check("فيه بكرة", "بكرة" in t, t[:900])

    # تحضير الخطة
    rows = plus.plan_prep_rows()
    check("فيه ملفات", len(rows) > 0, rows)
    check("فيه مادة", any(r["sid"] == "fiqh" for r in rows), rows)

    t = plus.plan_prep_text()
    check("فيه العنوان", "تحضير خطة النهارده" in t, t[:200])
    check("فيه ابدأ", "ابدأ بـ" in t, t[:700])
    check("فيه كلام المدرس", "كلام مدرس" in t, t[:600])

    # كل الملفات خلصت
    st = plus.load()
    for sid in ("fiqh", "alg"):
        for title in plus.file_titles(sid):
            st["items"][plus.key(sid, title)] = {"done": plus.today(), "reviews": 0,
                                                 "next": "", "saved": False}
    plus.save(st)
    t = plus.plan_prep_text()
    check("فاضية", "خطتك فاضية" in t, t[:300])

    # من الأوامر
    out = plus.handle_command("/dayend")
    check("أمر dayend", out and "حصيلة النهارده" in out[0], (out or [None])[0])
    out = plus.handle_command("/planprep")
    check("أمر planprep", out and "تحضير خطة النهارده" in out[0], (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه dayend", "/dayend" in h)
    check("الدليل فيه planprep", "/planprep" in h)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات حصيلة-اليوم ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
