#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /moodfit (طاقتك مقابل إنتاجك) + /planmix (توزيع الخطة) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-mf-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}, {"t": "الصلاة"}, {"t": "الزكاة"}]},
        {"k": "nahw", "n": "النحو", "items": [{"t": "المرفوعات"}, {"t": "المنصوبات"}]},
        {"k": "hadith", "n": "الحديث", "items": [{"t": "الأربعين"}]},
    ])
    t = plus.now_local().date()

    # ---------- ١) مفيش طاقة مسجلة
    b = plus.mood_fit(30, plus.load())
    check("١ صفر", b["n_high"] == 0 and b["n_low"] == 0, b)
    check("١ متوسطات", b["high"] is None, b)
    txt = plus.mood_fit_text(30, plus.load())
    check("١ نص", "لسه ما سجلتش طاقتك" in txt, txt)

    # ---------- ٢) أيام بطاقة عالية وأيام واطية
    d1 = t.isoformat()
    d2 = (t - dt.timedelta(days=1)).isoformat()
    d3 = (t - dt.timedelta(days=2)).isoformat()
    st = plus.load()
    st["mood"] = {d1: 5, d2: 4, d3: 2}
    st["items"] = {
        plus.key("fiqh", "الوضوء"): {"done": d1},
        plus.key("fiqh", "الصلاة"): {"done": d1},
        plus.key("nahw", "المرفوعات"): {"done": d2},
        plus.key("hadith", "الأربعين"): {"done": d3},
    }
    plus.save(st)
    b = plus.mood_fit(30, plus.load())
    check("٢ عالية", b["n_high"] == 2, b)
    check("٢ متوسط العالية", abs(b["high"] - 1.5) < 0.001, b)
    check("٢ واطية", b["n_low"] == 1, b)
    check("٢ متوسط الواطية", abs(b["low"] - 1.0) < 0.001, b)
    txt = plus.mood_fit_text(30, plus.load())
    check("٢ نص عالية", "طاقة عالية" in txt, txt)
    check("٢ نص واطية", "طاقة واطية" in txt, txt)
    check("٢ نص الفرق", "الفرق" in txt, txt)

    # ---------- ٣) خارج النافذة
    st = plus.load()
    st["mood"] = {(t - dt.timedelta(days=60)).isoformat(): 5}
    plus.save(st)
    b = plus.mood_fit(30, plus.load())
    check("٣ بره النافذة", b["n_high"] == 0, b)

    # ---------- ٤) توزيع الخطة: فاضية
    st = plus.load()
    st["mood"] = {}
    st["plan_assigned"] = {}
    plus.save(st)
    check("٤ فاضي", all(r["count"] == 0 for r in plus.plan_mix(plus.load())), plus.plan_mix(plus.load()))
    txt = plus.plan_mix_text(plus.load())
    check("٤ نص", "مفيش ملفات في الخطة" in txt, txt)

    # ---------- ٥) توزيع غير متوازن
    st = plus.load()
    st["items"] = {}
    st["plan_assigned"] = {
        plus.key("fiqh", "الوضوء"): t.isoformat(),
        plus.key("fiqh", "الصلاة"): t.isoformat(),
        plus.key("fiqh", "الزكاة"): t.isoformat(),
        plus.key("nahw", "المنصوبات"): t.isoformat(),
    }
    st["exams"] = {"hadith": (t + dt.timedelta(days=3)).isoformat()}
    plus.save(st)
    rows = plus.plan_mix(plus.load())
    check("٥ الأكتر الأول", rows[0]["sid"] == "fiqh" and rows[0]["count"] == 3, rows)
    nahw = [r for r in rows if r["sid"] == "nahw"][0]
    check("٥ النحو", nahw["count"] == 1, rows)
    hadith = [r for r in rows if r["sid"] == "hadith"][0]
    check("٥ الحديث صفر", hadith["count"] == 0, rows)
    check("٥ أيام امتحان الحديث", hadith["days"] == 3, rows)
    txt = plus.plan_mix_text(plus.load())
    check("٥ نص الإجمالي", "في الخطة <b>4</b> ملف" in txt, txt)
    check("٥ نص الأكتر", "أكتر مادة واخدة وقت" in txt, txt)
    check("٥ نص الإنذار", "مفيش ولا ملف في الخطة" in txt, txt)

    # ---------- ٦) ملف خلص مش محسوب
    st = plus.load()
    st["items"] = {plus.key("fiqh", "الوضوء"): {"done": t.isoformat()}}
    plus.save(st)
    rows = plus.plan_mix(plus.load())
    fiqh = [r for r in rows if r["sid"] == "fiqh"][0]
    check("٦ الخلصان مش محسوب", fiqh["count"] == 2, rows)

    # ---------- ٧) الأوامر شغالة
    for cmd in ("/moodfit", "/planmix"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, res is not None and isinstance(res[0], str) and res[0], res)
    res = plus.handle_command("/help")
    h = res[0] if res else ""
    for cmd in ("/moodfit", "/planmix"):
        check("الدليل فيه %s" % cmd, cmd in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
