#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /cardgoal (هدف البطاقات اليومي) + /hardplan (خطة الصعب قبل الامتحان) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-cgh-")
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

    # ---------- ١) هدف البطاقات: من غير هدف
    txt = plus.card_goal_text(plus.load())
    check("بطاقات: فيه العنوان", "هدف البطاقات اليومي" in txt, txt[:200])
    check("بطاقات: مفيش هدف", "مفيش هدف يومي" in txt, txt[:300])
    check("بطاقات: توجيه", "/cardgoal" in txt, txt[:300])

    # ---------- ٢) تحديد الهدف
    ok, msg = plus.set_card_goal_day(10, plus.load())
    check("بطاقات: الهدف اتحدد", ok is True, msg)
    check("بطاقات: الهدف في الرسالة", "<b>10</b>" in msg, msg)
    check("بطاقات: الهدف محفوظ", plus.load().get("card_goal_day") == 10,
          plus.load().get("card_goal_day"))
    txt = plus.card_goal_text(plus.load())
    check("بطاقات: فيه التقدم", "النهارده: <b>0</b> من <b>10</b> بطاقة (0%)" in txt, txt[:400])
    check("بطاقات: فيه الفاضل", "فاضل <b>10</b> بطاقة" in txt, txt[:500])

    # ---------- ٣) مراجعة بطاقات النهارده
    st = plus.load()
    st["notes_srs"] = {
        plus.key("fiqh", "الوضوء"): {"due": today.isoformat(), "reps": 1,
                                     "last": today.isoformat()},
        plus.key("nahw", "المرفوعات"): {"due": today.isoformat(), "reps": 2,
                                        "last": today.isoformat()},
    }
    plus.save(st)
    check("بطاقات: عدد النهارده ٢", plus.today_cards(plus.load()) == 2,
          plus.today_cards(plus.load()))
    txt = plus.card_goal_text(plus.load())
    check("بطاقات: ٢ من ١٠ (20%)", "النهارده: <b>2</b> من <b>10</b> بطاقة (20%)" in txt, txt[:400])

    # ---------- ٤) الهدف اتحقق
    ok, msg = plus.set_card_goal_day(2, plus.load())
    check("بطاقات: هدف ٢", ok is True, msg)
    txt = plus.card_goal_text(plus.load())
    check("بطاقات: خلّصت الهدف", "خلّصت هدف البطاقات" in txt, txt[:500])

    # ---------- ٥) أخطاء التحديد
    ok, msg = plus.set_card_goal_day("كلام", plus.load())
    check("بطاقات: رقم غلط مرفوض", ok is False, msg)
    ok, msg = plus.set_card_goal_day(500, plus.load())
    check("بطاقات: رقم كبير مرفوض", ok is False, msg)
    ok, msg = plus.set_card_goal_day(0, plus.load())
    check("بطاقات: ٠ يلغي", ok is True and plus.load().get("card_goal_day") == 0, msg)

    # ---------- ٦) خطة الصعب: مفيش صعب
    txt = plus.hard_plan_text(plus.load())
    check("صعب: فيه العنوان", "خطة الملفات الصعبة" in txt, txt[:200])
    check("صعب: مفيش صعب", "مفيش ملفات متعلّمة صعب" in txt, txt[:300])

    # ---------- ٧) خطة الصعب: مفيش امتحان
    st = plus.load()
    st["items"] = {
        plus.key("fiqh", "الوضوء"): {"done": "", "reviews": 0, "next": "",
                                     "saved": False, "hard": True},
        plus.key("nahw", "المرفوعات"): {"done": "", "reviews": 0, "next": "",
                                        "saved": False, "hard": True},
    }
    plus.save(st)
    txt = plus.hard_plan_text(plus.load())
    check("صعب: مفيش امتحان", "مفيش امتحان قريب" in txt, txt[:400])
    check("صعب: المادتين ظاهرين", "الفقه" in txt and "النحو" in txt, txt[:500])
    check("صعب: عدد كل مادة", txt.count("1 ملف") == 2, txt[:500])

    # ---------- ٨) خطة الصعب: امتحان قريب
    st = plus.load()
    st["exams"] = {"fiqh": (today + dt.timedelta(days=4)).isoformat()}
    plus.save(st)
    txt = plus.hard_plan_text(plus.load())
    check("صعب: فيه أقرب امتحان", "أقرب امتحان" in txt, txt[:400])
    check("صعب: فاضل ٤ أيام", "فاضل 4 يوم" in txt, txt[:400])
    check("صعب: عدد ملفات المادة", "عندك <b>1</b> ملف صعب فيها" in txt, txt[:500])
    check("صعب: فيه الملف", "الوضوء" in txt, txt[:600])
    check("صعب: فيه أمر المراجعة", "/hardrev" in txt, txt[-200:])

    # ---------- ٩) الأوامر في الدليل
    names = [c for _, rows in plus.HELP_GROUPS for c, _ in rows]
    check("/cardgoal في الدليل", "/cardgoal" in names, names[-6:])
    check("/hardplan في الدليل", "/hardplan" in names, names[-6:])

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
