#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /sessionslip (كشف جلسات التركيز) + /topicslip (كشف المواضيع) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-ssl-")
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
    ])
    today = plus.now_local().date()

    # ---------- ١) كشف الجلسات: فاضي
    txt = plus.sessions_slip_text(14, plus.load())
    check("جلسات: فيه العنوان", "كشف جلسات التركيز" in txt, txt[:200])
    check("جلسات: فاضي", "مفيش جلسات مسجلة" in txt, txt[:300])

    # ---------- ٢) كشف الجلسات: بيانات
    st = plus.load()
    st["sessions_log"] = [
        {"ts": "%s 10:00:00" % today.isoformat(), "min": 25},
        {"ts": "%s 18:00:00" % today.isoformat(), "min": 15},
        {"ts": "%s 09:00:00" % (today - dt.timedelta(days=1)).isoformat(), "min": 40},
    ]
    plus.save(st)
    txt = plus.sessions_slip_text(14, plus.load())
    check("جلسات: فيه النهارده", today.isoformat() in txt, txt[:400])
    check("جلسات: ٤٠ دقيقة في اليوم", "40 دقيقة" in txt, txt[:400])
    check("جلسات: الإجمالي", "الإجمالي: 80 دقيقة على 2 يوم" in txt, txt[:600])
    check("جلسات: المتوسط", "المتوسط في اليوم النشط: 40 دقيقة" in txt, txt[:600])
    check("جلسات: أحسن يوم", "أحسن يوم" in txt, txt[:700])

    # ---------- ٣) كشف الجلسات: هدف الأسبوع
    ok, msg = plus.set_week_focus_goal(160, plus.load())
    check("هدف الأسبوع اتحدد", ok is True, msg)
    txt = plus.sessions_slip_text(14, plus.load())
    check("جلسات: هدف الأسبوع", "هدف الأسبوع: 160 دقيقة" in txt, txt[:800])
    check("جلسات: نسبة الهدف", "50%" in txt, txt[:800])

    # ---------- ٤) كشف المواضيع: فاضي
    txt = plus.topics_slip_text(plus.load())
    check("مواضيع: فيه العنوان", "كشف المواضيع والثقة" in txt, txt[:200])
    check("مواضيع: فاضي", "مفيش مواضيع مسجلة" in txt, txt[:300])

    # ---------- ٥) كشف المواضيع: بيانات
    plus.add_topic("fiqh", "الوضوء", 4, st=plus.load())
    plus.add_topic("fiqh", "الصلاة", 1, st=plus.load())
    plus.topic_note_add("fiqh::الصلاة", "محتاج أراجع الشروط", plus.load())
    plus.topic_rev_done("fiqh::الوضوء", plus.load())
    txt = plus.topics_slip_text(plus.load())
    check("مواضيع: فيه المادة", "الفقه" in txt, txt[:400])
    check("مواضيع: الموضوع القوي", "الوضوء — 4/٥" in txt, txt[:500])
    check("مواضيع: الموضوع الضعيف", "الصلاة — 1/٥" in txt, txt[:500])
    check("مواضيع: الأضعف الأول", txt.index("الصلاة —") < txt.index("الوضوء —"), txt[:500])
    check("مواضيع: فيه الملاحظة", "ملاحظة: محتاج أراجع الشروط" in txt, txt[:600])
    check("مواضيع: فيه آخر مراجعة", "آخر مراجعة" in txt, txt[:600])
    check("مواضيع: الإجمالي", "إجمالي المواضيع: 2" in txt, txt[:700])
    check("مواضيع: عدد الضعيف", "مواضيع ثقتك فيها ٢/٥ أو أقل: 1" in txt, txt[:800])

    # ---------- ٦) الأوامر والماركرات
    names = [c for _, rows in plus.HELP_GROUPS for c, _ in rows]
    check("/sessionslip في الدليل", "/sessionslip" in names, names[-6:])
    check("/topicslip في الدليل", "/topicslip" in names, names[-6:])
    bot_src = (HERE / "bot.py").read_text(encoding="utf-8")
    check("ماركر sessionslip", 'doc == "sessionslip"' in bot_src, "")
    check("ماركر topicslip", 'doc == "topicslip"' in bot_src, "")
    check("bot بيستخدم sessions_slip_text", "plus.sessions_slip_text()" in bot_src, "")
    check("bot بيستخدم topics_slip_text", "plus.topics_slip_text()" in bot_src, "")

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
