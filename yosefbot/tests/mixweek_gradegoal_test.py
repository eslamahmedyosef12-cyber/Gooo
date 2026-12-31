#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /mixweek (أسبوع منوّع) + /gradegoal (الطريق للهدف) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-mwg-")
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
    today = plus.now_local().date()

    # ---------- ١) أسبوع منوّع: مفيش بيانات
    txt = plus.mix_week_text(7, plus.load())
    check("أسبوع: فيه العنوان", "خطة أسبوع منوّعة" in txt, txt[:200])
    check("أسبوع: رسالة فاضية", "مفيش حاجة مستحقة" in txt or "/plan" in txt, txt[:300])

    # ---------- ٢) أسبوع منوّع: بلوكات
    st = plus.load()
    st["notes_srs"] = {plus.key("fiqh", "الوضوء"): {"due": today.isoformat(), "reps": 1}}
    st["items"] = {plus.key("nahw", "المرفوعات"): {"done": "", "reviews": 0,
                                                  "next": "", "saved": False, "hard": True}}
    plus.save(st)
    plus.add_topic("fiqh", "الصلاة", 1, st=plus.load())
    txt = plus.mix_week_text(7, plus.load())
    check("أسبوع: النهارده", "النهارده" in txt, txt[:400])
    check("أسبوع: بكرة", "بكرة" in txt, txt[:600])
    check("أسبوع: أمر البطاقات", "/reviewall" in txt, txt[:600])
    check("أسبوع: أمر الصعب", "/hardrev" in txt, txt[:700])
    check("أسبوع: أمر المواضيع", "/topicrev" in txt, txt[:800])
    check("أسبوع: ٧ أيام", txt.count("ابدأ:") == 7, txt.count("ابدأ:"))
    check("أسبوع: تاريخ النهارده", today.strftime("%m-%d") in txt, txt[:300])
    txt3 = plus.mix_week_text(3, plus.load())
    check("أسبوع ٣ أيام", txt3.count("ابدأ:") == 3, txt3.count("ابدأ:"))

    # ---------- ٣) الطريق للهدف: مفيش أهداف
    txt = plus.grade_goal_text(plus.load())
    check("هدف: فيه العنوان", "الطريق لهدفك" in txt, txt[:200])
    check("هدف: رسالة مفيش أهداف", "مفيش أهداف" in txt, txt[:300])
    check("هدف: توجيه", "/target" in txt, txt[:300])

    # ---------- ٤) الطريق للهدف: هدف فوق الحالي
    ok, msg = plus.add_grade("fiqh", "18/20", "اختبار ١", st=plus.load())
    check("درجة اتسجلت", ok is True, msg)
    plus.set_target("fiqh", 95, st=plus.load())
    txt = plus.grade_goal_text(plus.load())
    check("هدف: فيه المادة", "الفقه" in txt, txt[:400])
    check("هدف: فيه الحالي", "إنت 90%" in txt, txt[:400])
    check("هدف: فيه المطلوب", "محتاج 100% في اللي فاضل" in txt or "محتاج" in txt, txt[:500])

    # ---------- ٥) الطريق للهدف: هدف متحقق
    plus.set_target("fiqh", 80, st=plus.load())
    txt = plus.grade_goal_text(plus.load())
    check("هدف: وصلت هدفك", "وصلت هدفك" in txt, txt[:500])
    check("هدف: توجيه للتفاصيل", "/targets" in txt, txt[-200:])

    # ---------- ٦) الأوامر في الدليل
    names = [c for _, rows in plus.HELP_GROUPS for c, _ in rows]
    check("/mixweek في الدليل", "/mixweek" in names, names[-6:])
    check("/gradegoal في الدليل", "/gradegoal" in names, names[-6:])

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
