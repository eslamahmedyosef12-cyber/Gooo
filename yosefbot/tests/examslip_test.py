#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examslip (كشف الامتحانات كملف) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-esl-")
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

    # ---------- ١) مفيش امتحانات
    txt = plus.exams_slip_text(plus.load())
    check("كشف: فيه العنوان", "كشف امتحاناتي" in txt, txt[:200])
    check("كشف: مفيش امتحانات", "مفيش امتحانات مسجلة" in txt, txt[:300])

    # ---------- ٢) امتحان قريب
    st = plus.load()
    st["exams"] = {"fiqh": (today + dt.timedelta(days=3)).isoformat()}
    plus.save(st)
    ok, msg = plus.set_exam_time("fiqh", "09:00", plus.load())
    check("وقت الامتحان اتسجل", ok is True, msg)
    ok, msg = plus.set_exam_place("fiqh", "قاعة 3", plus.load())
    check("مكان الامتحان اتسجل", ok is True, msg)
    txt = plus.exams_slip_text(plus.load())
    check("كشف: فيه المادة", "الفقه" in txt, txt[:400])
    check("كشف: فاضل ٣ أيام", "فاضل 3 يوم" in txt, txt[:400])
    check("كشف: فيه الوقت", "09:00" in txt, txt[:500])
    check("كشف: فيه المكان", "قاعة 3" in txt, txt[:500])
    check("كشف: فاضل في الخطة", "فاضل في الخطة" in txt, txt[:600])
    check("كشف: الشنطة", "الشنطة جاهزة" in txt, txt[-300:])
    check("كشف: أول امتحان", "أول امتحان" in txt, txt[-300:])

    # ---------- ٣) امتحان فات
    st = plus.load()
    st["exams"] = {"nahw": (today - dt.timedelta(days=2)).isoformat()}
    plus.save(st)
    txt = plus.exams_slip_text(plus.load())
    check("كشف: الفايت مكتوب", "فات من 2 يوم" in txt or "عدّى" in txt, txt[:400])
    check("كشف: مفيش جاي", "امتحانات جاية: 0" in txt, txt[-300:])

    # ---------- ٤) فحص بيانات الامتحانات
    st = plus.load()
    st["exams"] = {"nahw": (today + dt.timedelta(days=2)).isoformat()}
    plus.save(st)
    txt = plus.exam_data_text(plus.load())
    check("فحص: فيه العنوان", "فحص بيانات امتحاناتك" in txt, txt[:200])
    check("فحص: ناقص", "ناقص:" in txt, txt[:400])
    check("فحص: أمر الوقت", "/examtime nahw" in txt, txt[:500])
    plus.set_exam_time("nahw", "09:00", plus.load())
    plus.set_exam_place("nahw", "قاعة 3", plus.load())
    txt = plus.exam_data_text(plus.load())
    check("فحص: كاملة", "البيانات كاملة" in txt, txt[:400])
    check("فحص: صفر ناقص", "ناقصة بيانات: <b>0</b>" in txt, txt[-300:])

    # ---------- ٥) الماركر والأمر
    names = [c for _, rows in plus.HELP_GROUPS for c, _ in rows]
    check("/examslip في الدليل", "/examslip" in names, names[-6:])
    check("/examdata في الدليل", "/examdata" in names, names[-6:])
    bot_src = (HERE / "bot.py").read_text(encoding="utf-8")
    check("ماركر examsllip", 'doc == "examslip"' in bot_src, "")
    check("bot بيستخدم exams_slip_text", "plus.exams_slip_text()" in bot_src, "")

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
