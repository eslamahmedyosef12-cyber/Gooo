#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /weekfile (تقرير الأسبوع كملف) + /targetslip (كشف الأهداف) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-wts-")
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

    # ---------- ١) تقرير الأسبوع: طالب جديد
    txt = plus.week_slip_text(plus.load())
    check("أسبوع: فيه العنوان", "تقرير الأسبوع" in txt, txt[:200])
    check("أسبوع: فيه التاريخ", today.isoformat() in txt, txt[:200])
    check("أسبوع: ملفات ٠", "ملفات خلصتها الأسبوع ده: 0" in txt, txt[:400])
    check("أسبوع: الدقايق", "دقايق التركيز: 0 على 0 يوم" in txt, txt[:400])
    check("أسبوع: مفيش درجات", "مفيش درجات مسجلة الأسبوع ده" in txt, txt[:600])
    check("أسبوع: مفيش امتحانات", "مفيش امتحانات مسجلة" in txt, txt[:700])

    # ---------- ٢) تقرير الأسبوع: بيانات
    plus.mark("fiqh", "الوضوء")
    st = plus.load()
    st["minutes_by_day"] = {today.isoformat(): 50,
                            (today - dt.timedelta(days=2)).isoformat(): 30}
    plus.save(st)
    ok, msg = plus.add_grade("fiqh", "18/20", "اختبار", st=plus.load())
    check("درجة اتسجلت", ok is True, msg)
    st = plus.load()
    st["exams"] = {"nahw": (today + dt.timedelta(days=3)).isoformat()}
    st.setdefault("items", {})[plus.key("nahw", "المرفوعات")] = {
        "done": "", "reviews": 0, "next": "", "saved": False, "hard": True}
    plus.save(st)
    txt = plus.week_slip_text(plus.load())
    check("أسبوع: ملف واحد خلص", "ملفات خلصتها الأسبوع ده: 1" in txt, txt[:400])
    check("أسبوع: ٨٠ دقيقة", "دقايق التركيز: 80 على 2 يوم" in txt, txt[:400])
    check("أسبوع: فيه الدرجة", "الفقه — 18/20 (90%)" in txt, txt[:600])
    check("أسبوع: فيه الامتحان", "فاضل 3 يوم" in txt, txt[:800])
    check("أسبوع: فيه الصعب", "ملفات متعلّمة صعب: 1" in txt, txt[-300:])

    # ---------- ٣) كشف الأهداف: مفيش أهداف
    txt = plus.targets_slip_text(plus.load())
    check("أهداف: فيه العنوان", "كشف الأهداف والدرجات" in txt, txt[:200])
    check("أهداف: مفيش أهداف", "مفيش أهداف محددة" in txt, txt[:300])

    # ---------- ٤) كشف الأهداف: بيانات
    plus.set_target("fiqh", 95, st=plus.load())
    plus.set_target("nahw", 80, st=plus.load())
    txt = plus.targets_slip_text(plus.load())
    check("أهداف: فيه الفقه", "الفقه (هدفك 95%)" in txt, txt[:400])
    check("أهداف: فيه النحو", "النحو (هدفك 80%)" in txt, txt[:600])
    check("أهداف: فيه الدرجة", "18/20 (90%)" in txt, txt[:600])
    check("أهداف: فيه الجامع", "جامع: 90%" in txt, txt[:700])
    check("أهداف: فيه المطلوب", "محتاج 100% في اللي فاضل" in txt, txt[:800])
    check("أهداف: مادة من غير درجات", "مفيش درجات مسجلة" in txt, txt[:800])

    # ---------- ٥) الأوامر والماركرات
    names = [c for _, rows in plus.HELP_GROUPS for c, _ in rows]
    check("/weekfile في الدليل", "/weekfile" in names, names[-6:])
    check("/targetslip في الدليل", "/targetslip" in names, names[-6:])
    bot_src = (HERE / "bot.py").read_text(encoding="utf-8")
    check("ماركر weekfile", 'doc == "weekfile"' in bot_src, "")
    check("ماركر targetslip", 'doc == "targetslip"' in bot_src, "")
    check("bot بيستخدم week_slip_text", "plus.week_slip_text()" in bot_src, "")
    check("bot بيستخدم targets_slip_text", "plus.targets_slip_text()" in bot_src, "")

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
