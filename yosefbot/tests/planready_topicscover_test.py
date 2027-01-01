#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /planready (خطتك كفاية؟) + /topicscover (تغطية المواضيع) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-ptc-")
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

    # ---------- ١) الخطة: مفيش امتحانات
    txt = plus.plan_ready_text(plus.load())
    check("خطة: فيه العنوان", "هل خطتك كفاية" in txt, txt[:200])
    check("خطة: مفيش امتحانات", "مفيش امتحانات مسجلة" in txt, txt[:300])

    # ---------- ٢) الخطة: امتحان بعيد بملفات قليلة
    st = plus.load()
    st["exams"] = {"nahw": (today + dt.timedelta(days=6)).isoformat()}
    plus.save(st)
    txt = plus.plan_ready_text(plus.load())
    check("خطة: فيه المادة", "النحو" in txt, txt[:400])
    check("خطة: فاضل أيام", "فاضل" in txt, txt[:400])
    check("خطة: ✅ أو ⚠️", ("✅" in txt or "⚠️" in txt), txt[:400])

    # ---------- ٣) الخطة: امتحان بكرة بملفات كتير
    st = plus.load()
    st["exams"] = {"fiqh": (today + dt.timedelta(days=1)).isoformat()}
    plus.save(st)
    txt = plus.plan_ready_text(plus.load())
    check("خطة: امتحان بكرة", "في <b>1</b> يوم" in txt, txt[:500])
    check("خطة: مواد محتاجة قرار أو تمام",
          ("مواد محتاجة قرار" in txt) or ("ماشية مع امتحاناتك" in txt), txt[-400:])

    # ---------- ٤) الخطة: امتحان النهارده
    st = plus.load()
    st["exams"] = {"fiqh": today.isoformat()}
    plus.save(st)
    txt = plus.plan_ready_text(plus.load())
    check("خطة: امتحان النهارده", "امتحان النهارده" in txt, txt[:500])

    # ---------- ٥) التغطية: مفيش مواضيع
    txt = plus.topics_cover_text(plus.load())
    check("تغطية: فيه العنوان", "تغطية مواضيعك" in txt, txt[:200])
    check("تغطية: مفيش مواضيع", "مفيش مواضيع مسجلة" in txt, txt[:300])

    # ---------- ٦) التغطية: مواضيع مسجلة
    plus.add_topic("fiqh", "الوضوء", 4, st=plus.load())
    txt = plus.topics_cover_text(plus.load())
    check("تغطية: فيه الفقه", "الفقه" in txt, txt[:400])
    check("تغطية: ١ موضوع من ٢", "1 موضوع من 2 ملف" in txt, txt[:400])
    check("تغطية: فيه النسبة", "(50%)" in txt, txt[:400])
    check("تغطية: فيه الامتحان", "امتحان" in txt, txt[:400])
    check("تغطية: تحذير التغطية", "تغطيتك" in txt, txt[-400:])
    plus.add_topic("nahw", "المرفوعات", 3, st=plus.load())
    txt = plus.topics_cover_text(plus.load())
    check("تغطية: مادتين", txt.count("موضوع من") == 2, txt[:600])

    # ---------- ٧) الأوامر في الدليل
    names = [c for _, rows in plus.HELP_GROUPS for c, _ in rows]
    check("/planready في الدليل", "/planready" in names, names[-6:])
    check("/topicscover في الدليل", "/topicscover" in names, names[-6:])

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
