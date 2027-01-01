#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /moodslip (كشف الطاقة) + /sleepslip (كشف النوم) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-mss-")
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
    plus.update_sections([{"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}]}])
    today = plus.now_local().date()

    # ---------- ١) كشف الطاقة: فاضي
    txt = plus.mood_slip_text(14, plus.load())
    check("طاقة: فيه العنوان", "كشف طاقتي" in txt, txt[:200])
    check("طاقة: فاضي", "مفيش تسجيل طاقة" in txt, txt[:300])
    check("طاقة: توجيه", "/mood" in txt, txt[:300])

    # ---------- ٢) كشف الطاقة: بيانات
    st = plus.load()
    st["mood"] = {today.isoformat(): 4,
                  (today - dt.timedelta(days=1)).isoformat(): 2}
    st["minutes_by_day"] = {today.isoformat(): 45,
                            (today - dt.timedelta(days=1)).isoformat(): 10}
    st["mood_why"] = {(today - dt.timedelta(days=1)).isoformat(): "نمت متأخر"}
    plus.save(st)
    txt = plus.mood_slip_text(14, plus.load())
    check("طاقة: فيه النهارده", today.isoformat() in txt, txt[:400])
    check("طاقة: فيه ٤/٥", "4/٥ (كويس)" in txt, txt[:400])
    check("طاقة: فيه ٢/٥", "2/٥ (تعبان)" in txt, txt[:600])
    check("طاقة: فيه التركيز", "تركيز 45 دقيقة" in txt, txt[:400])
    check("طاقة: فيه السبب", "السبب: نمت متأخر" in txt, txt[:700])
    check("طاقة: فيه المتوسط", "متوسط طاقتك: 3.0/٥ على 2 يوم" in txt, txt[-300:])
    check("طاقة: أيام واطية", "أيام طاقتك واطية: 1" in txt, txt[-300:])

    # ---------- ٣) كشف النوم: فاضي
    txt = plus.sleep_slip_text(14, plus.load())
    check("نوم: فيه العنوان", "كشف نومي" in txt, txt[:200])
    check("نوم: فاضي", "مفيش نوم مسجل" in txt, txt[:300])
    check("نوم: توجيه", "/sleep" in txt, txt[:300])

    # ---------- ٤) كشف النوم: بيانات
    st = plus.load()
    d0 = today.isoformat()
    d1 = (today - dt.timedelta(days=1)).isoformat()
    d2 = (today - dt.timedelta(days=2)).isoformat()
    st["sleep"] = {d0: 8, d1: 5, d2: 7.5}
    st["minutes_by_day"] = {d0: 90, d1: 20, d2: 60}
    plus.save(st)
    txt = plus.sleep_slip_text(14, plus.load())
    check("نوم: فيه النهارده", d0 in txt, txt[:400])
    check("نوم: فيه ٨ ساعة", "8 ساعة" in txt, txt[:400])
    check("نوم: فيه ٧.٥ ساعة", "7.5 ساعة" in txt, txt[:500])
    check("نوم: فيه التركيز بعد النوم", "تركيز اليوم اللي بعده" in txt, txt[:400])
    check("نوم: فيه المتوسط", "متوسط نومك: 6.8 ساعة على 3 يوم مسجل" in txt, txt[-400:])
    check("نوم: أيام كفاية", "أيام نوم كفاية (٧+): 2" in txt, txt[-300:])
    check("نوم: أيام قليل", "أيام نوم قليل (أقل من ٦): 1" in txt, txt[-300:])

    # ---------- ٥) الأوامر والماركرات
    names = [c for _, rows in plus.HELP_GROUPS for c, _ in rows]
    check("/moodslip في الدليل", "/moodslip" in names, names[-6:])
    check("/sleepslip في الدليل", "/sleepslip" in names, names[-6:])
    bot_src = (HERE / "bot.py").read_text(encoding="utf-8")
    check("ماركر moodslip", 'doc == "moodslip"' in bot_src, "")
    check("ماركر sleepslip", 'doc == "sleepslip"' in bot_src, "")
    check("bot بيستخدم mood_slip_text", "plus.mood_slip_text()" in bot_src, "")
    check("bot بيستخدم sleep_slip_text", "plus.sleep_slip_text()" in bot_src, "")

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
