#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /sessionstreak (سلسلة جلسات التركيز) + /subjectnext (خطوة كل مادة) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-ss-")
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
        {"k": "hadith", "n": "الحديث", "items": []},
    ])
    t = plus.now_local().date()

    # ---------- ١) مفيش جلسات
    b = plus.session_streak(plus.load())
    check("١ صفر", b["streak"] == 0 and b["total"] == 0, b)
    txt = plus.session_streak_text(plus.load())
    check("١ نص", "لسه ما سجلتش جلسة تركيز" in txt, txt)
    check("١ أمر", "/focus" in txt, txt)

    # ---------- ٢) جلسة النهارده
    st = plus.load()
    st["sessions_log"] = [{"ts": t.isoformat() + "T18:00:00", "min": 25}]
    plus.save(st)
    b = plus.session_streak(plus.load())
    check("٢ سلسلة ١", b["streak"] == 1, b)
    check("٢ أحسن ١", b["best"] == 1, b)
    check("٢ آخر يوم", b["last"] == t.isoformat(), b)
    txt = plus.session_streak_text(plus.load())
    check("٢ نص", "سلسلتك الحالية: <b>1 يوم</b>" in txt, txt)

    # ---------- ٣) ٣ أيام ورا بعض
    st = plus.load()
    st["sessions_log"] = [{"ts": (t - dt.timedelta(days=i)).isoformat() + "T17:00:00", "min": 20}
                          for i in range(3)]
    plus.save(st)
    b = plus.session_streak(plus.load())
    check("٣ سلسلة ٣", b["streak"] == 3, b)
    check("٣ إجمالي", b["total"] == 3, b)
    txt = plus.session_streak_text(plus.load())
    check("٣ نص أحسن", "أحسن سلسلة" in txt, txt)

    # ---------- ٤) فجوة: النهارده فاضي وأمس فيه جلسة
    st = plus.load()
    st["sessions_log"] = [{"ts": (t - dt.timedelta(days=1)).isoformat() + "T17:00:00", "min": 20},
                          {"ts": (t - dt.timedelta(days=2)).isoformat() + "T17:00:00", "min": 20},
                          {"ts": (t - dt.timedelta(days=6)).isoformat() + "T17:00:00", "min": 20}]
    plus.save(st)
    b = plus.session_streak(plus.load())
    check("٤ السلسلة من أمس", b["streak"] == 2, b)
    check("٤ أحسن", b["best"] == 2, b)
    check("٤ إجمالي", b["total"] == 3, b)

    # ---------- ٥) انقطاع كامل
    st = plus.load()
    st["sessions_log"] = [{"ts": (t - dt.timedelta(days=5)).isoformat() + "T17:00:00", "min": 20}]
    plus.save(st)
    b = plus.session_streak(plus.load())
    check("٥ صفر", b["streak"] == 0, b)
    check("٥ أحسن لسه", b["best"] == 1, b)
    txt = plus.session_streak_text(plus.load())
    check("٥ نص القطع", "السلسلة اتقطعت" in txt, txt)

    # ---------- ٦) خطوة كل مادة: مادة من غير ملفات
    rows = plus.subject_next_rows(plus.load())
    check("٦ تلات مواد", len(rows) == 3, rows)
    hadith = [r for r in rows if r["sid"] == "hadith"][0]
    check("٦ الحديث فاضي", hadith["empty"] is True, hadith)
    check("٦ خطوة الفاضي", "ضيف أول ملف" in hadith["step"], hadith)
    check("٦ الأول اللي محتاج خطة", rows[0]["sid"] == "fiqh", rows)
    check("٦ الفاضي آخر واحد", rows[-1]["sid"] == "hadith", rows)

    # ---------- ٧) مادة من غير خطة
    fiqh = [r for r in rows if r["sid"] == "fiqh"][0]
    check("٧ مفيش خطة", fiqh["plan"] == 0, fiqh)
    check("٧ فاضل ٢", fiqh["left"] == 2, fiqh)
    check("٧ خطوة خطة", "في خطة النهارده" in fiqh["step"], fiqh)
    check("٧ السبب", "من غير خطة" in fiqh["why"], fiqh)

    # ---------- ٨) مادة في الخطة
    plus.plan_move("nahw::المرفوعات", t.isoformat())
    rows = plus.subject_next_rows(plus.load())
    nahw = [r for r in rows if r["sid"] == "nahw"][0]
    check("٨ في الخطة", nahw["plan"] == 1, nahw)
    check("٨ خطوة شغل", "اشتغل على" in nahw["step"], nahw)
    check("٨ السبب", "في الخطة" in nahw["why"], nahw)

    # ---------- ٩) مادة خلصت
    st = plus.load()
    st["items"][plus.key("nahw", "المرفوعات")] = {"done": t.isoformat()}
    plus.save(st)
    rows = plus.subject_next_rows(plus.load())
    nahw = [r for r in rows if r["sid"] == "nahw"][0]
    check("٩ خلصت", nahw["left"] == 0, nahw)
    check("٩ خطوة مراجعة", "المادة خلصت" in nahw["step"], nahw)

    # ---------- ١٠) النص والأوامر
    txt = plus.subject_next_text(plus.load())
    check("١٠ العنوان", "خطوة كل مادة" in txt, txt)
    check("١٠ أول مادة", "أول مادة محتاجة وقفة" in txt, txt)
    for cmd in ("/sessionstreak", "/subjectnext"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, res is not None and isinstance(res[0], str) and res[0], res)
    res = plus.handle_command("/help")
    h = res[0] if res else ""
    for cmd in ("/sessionstreak", "/subjectnext"):
        check("الدليل فيه %s" % cmd, cmd in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
