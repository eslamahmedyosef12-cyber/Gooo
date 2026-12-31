#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /weekprize (مكافأة الأسبوع) + /badge (الشارات) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-wpb-")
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
    t = plus.now_local().date()

    # ---------- ١) مفيش مكافأة
    txt = plus.week_prize_text(plus.load())
    check("مفيش مكافأة", "مفيش مكافأة" in txt, txt[:200])
    ok, msg = plus.week_prize_set("", plus.load())
    check("نص فاضي مرفوض", ok is False, msg)
    ok, msg = plus.week_prize_set("ف", plus.load())
    check("نص قصير مرفوض", ok is False, msg)

    ok, msg = plus.week_prize_set("فيلم يوم الجمعة", plus.load())
    check("المكافأة اتحددت", ok is True, msg)
    st = plus.load()
    check("المكافأة محفوظة", plus.week_prize_get(st) == "فيلم يوم الجمعة",
          st.get("week_prize"))
    check("مفتاح الأسبوع صح", st["week_prize"]["w"] == plus.week_key(), st["week_prize"])

    txt = plus.week_prize_text(plus.load())
    check("النص فيها المكافأة", "فيلم يوم الجمعة" in txt, txt[:300])
    check("النص بيطلب أهداف", "wgoal" in txt, txt[:500])

    # ---------- ٢) أهداف الأسبوع والتقدم
    st = plus.load()
    st["files_week_goal"] = 2
    st["focus_goal_week"] = 60
    st["items"] = {"fiqh::الوضوء": {"done": t.isoformat()}}
    st["minutes_by_day"] = {t.isoformat(): 45}
    plus.save(st)
    p = plus.week_progress(plus.load())
    check("ملف واحد", p["files"] == 1, p)
    check("٤٥ دقيقة", p["minutes"] == 45, p)

    txt = plus.week_prize_text(plus.load())
    check("النص فيه هدف الملفات", "هدف الملفات: 1 من 2" in txt, txt[:600])
    check("النص فيه هدف الدقايق", "هدف الدقايق: 45 من 60" in txt, txt[:600])
    check("لسه ما استحقش", "كمّل شغل الأسبوع" in txt, txt[:700])

    st = plus.load()
    st["items"]["fiqh::الصلاة"] = {"done": t.isoformat()}
    st["minutes_by_day"] = {t.isoformat(): 70}
    plus.save(st)
    txt = plus.week_prize_text(plus.load())
    check("استحق المكافأة", "استحقيت المكافأة" in txt, txt[:700])

    ok, msg = plus.week_prize_set("off", plus.load())
    check("المكافأة اتشالت", ok is True and "اتشالت" in msg, msg)
    check("مفيش مكافأة بعد المسح", plus.week_prize_get(plus.load()) == "",
          plus.load().get("week_prize"))

    # ---------- ٣) الشارات
    txt = plus.badge_text(plus.load())
    check("الشارات بتتعرض", "شاراتك" in txt, txt[:200])
    check("شارة أول ملف", "أول ملف تخلصه" in txt, txt[:600])
    rows = plus.badge_rows(plus.load())
    got = [b["title"] for b in rows if b["cur"] >= b["target"]]
    check("كسب شارة أول ملف", "أول ملف تخلصه" in got, got)
    check("لسه ما كسبش ٥٠ ملف", "٥٠ ملف" not in got, got)

    st = plus.load()
    st["streak"] = 7
    st["minutes"] = 620
    st["grades"] = {"fiqh": [{"s": 18, "m": 20, "w": 1, "t": "اختبار", "d": t.isoformat()}]}
    plus.save(st)
    rows = plus.badge_rows(plus.load())
    by = {b["title"]: b for b in rows}
    check("سلسلة ٧ أيام كسبها", by["سلسلة ٧ أيام"]["cur"] == 7, by["سلسلة ٧ أيام"])
    check("١٠ ساعات تركيز كسبها", by["١٠ ساعات تركيز"]["cur"] == 600,
          by["١٠ ساعات تركيز"])
    check("٥٠ ساعة لسه", by["٥٠ ساعة تركيز"]["cur"] == 620, by["٥٠ ساعة تركيز"])
    check("درجة مسجلة", by["٥ درجات مسجلة"]["cur"] == 1, by["٥ درجات مسجلة"])

    txt = plus.badge_text(plus.load())
    check("النص فيه اللي كسبته", "اللي كسبته" in txt, txt[:500])
    check("النص فيه اللي جاي", "اللي جاي" in txt, txt[:800])

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
