#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: بحث في الأوامر /help كلمة + امتحانات متزاحمة /examsconflict (الخاص).

    python yosefbot/tests/helpsearch_examconflict_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-hs-")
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
        {"k": "sarf", "n": "الصرف", "items": [{"t": "الأفعال"}]},
    ])
    today = plus.now_local().date()

    # ---------- بحث في الأوامر
    check("بحث فاضي", "اكتب كلمة" in plus.help_search(""), plus.help_search("")[:80])
    txt = plus.help_search("خطة")
    check("لقى خطة", "/plan" in txt or "/plan" in txt.lower(), txt[:300])
    check("عنوان البحث", "نتايج البحث في الأوامر" in txt, txt[:120])
    txt = plus.help_search("zzzz")
    check("مفيش نتايج", "مفيش أمر فيه" in txt, txt[:200])

    # بحث بالأمر نفسه
    txt = plus.help_search("/notesby")
    check("لقى الأمر", "/notesby" in txt, txt[:300])

    # ---------- امتحانات متزاحمة
    txt = plus.exam_conflict_text()
    check("مفيش امتحانات", "مفيش امتحانات مسجلة" in txt, txt[:150])

    st = plus.load()
    st["exams"] = {"fiqh": (today + dt.timedelta(days=5)).isoformat()}
    plus.save(st)
    txt = plus.exam_conflict_text()
    check("امتحان واحد تمام", "موزّعة كويس" in txt, txt[:200])

    # نفس اليوم
    st = plus.load()
    st["exams"] = {"fiqh": (today + dt.timedelta(days=5)).isoformat(),
                   "nahw": (today + dt.timedelta(days=5)).isoformat()}
    plus.save(st)
    data = plus.exam_conflicts()
    check("اتلقى نفس اليوم", len(data["same"]) == 1 and len(data["same"][0]) == 2, data)
    txt = plus.exam_conflict_text()
    check("فيه تحذير أحمر", "في نفس اليوم" in txt, txt[:300])
    check("فيه الاسمين", "الفقه" in txt and "النحو" in txt, txt[:400])

    # ورا بعض
    st = plus.load()
    st["exams"] = {"fiqh": (today + dt.timedelta(days=5)).isoformat(),
                   "nahw": (today + dt.timedelta(days=6)).isoformat()}
    plus.save(st)
    data = plus.exam_conflicts()
    check("اتلقى ورا بعض", len(data["tight"]) == 1 and not data["same"], data)
    txt = plus.exam_conflict_text()
    check("فيه تحذير برتقالي", "يوم واحد بس بينهم" in txt, txt[:300])

    # متباعدين
    st = plus.load()
    st["exams"] = {"fiqh": (today + dt.timedelta(days=5)).isoformat(),
                   "nahw": (today + dt.timedelta(days=9)).isoformat(),
                   "sarf": (today + dt.timedelta(days=14)).isoformat()}
    plus.save(st)
    txt = plus.exam_conflict_text()
    check("مفيش تعارض", "موزّعة كويس" in txt, txt[:200])

    # ---------- من الأوامر
    out = plus.handle_command("/help خطة")
    check("أمر help بكلمة", out and "نتايج البحث" in out[0], (out or [None])[0])
    out = plus.handle_command("/help")
    check("help من غير كلمة", out and "/planmark" in out[0], (out or [None])[0])
    out = plus.handle_command("/examsconflict")
    check("أمر examsconflict", out and "امتحانات متزاحمة" in out[0], (out or [None])[0])
    out = plus.handle_command("/امتحانات_متزاحمة")
    check("العربي متزاحمة", out and "امتحانات متزاحمة" in out[0], (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه examsconflict", "/examsconflict" in h, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات بحث-الأوامر والامتحانات-المتزاحمة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
