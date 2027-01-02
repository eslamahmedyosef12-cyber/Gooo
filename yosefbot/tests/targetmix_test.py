#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /targetmix (توزيع أهدافك) + /moodmix (طاقتك على أيام الأسبوع) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-tm-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}]},
        {"k": "nahw", "n": "النحو", "items": [{"t": "المرفوعات"}]},
        {"k": "hadith", "n": "الحديث", "items": [{"t": "الأربعين"}]},
    ])
    t = plus.now_local().date()

    # ---------- ١) مفيش أهداف
    b = plus.target_mix_rows(plus.load())
    check("١ فاضي", b["rows"] == [], b)
    txt = plus.target_mix_text(plus.load())
    check("١ نص", "مفيش أهداف متحددة" in txt, txt)

    # ---------- ٢) هدفين
    st = plus.load()
    st["targets"] = {"fiqh": 90, "nahw": 70}
    st["grades"] = {"fiqh": [{"s": 18, "m": 20, "w": 1, "t": "اختبار", "d": t.isoformat()}]}
    plus.save(st)
    b = plus.target_mix_rows(plus.load())
    check("٢ هدفين", len(b["rows"]) == 2, b)
    check("٢ المجموع", b["total"] == 160, b)
    check("٢ الأول الأعلى هدف", b["rows"][0]["sid"] == "fiqh", b)
    check("٢ النصيب", b["rows"][0]["share"] == 56, b)
    nahw = [r for r in b["rows"] if r["sid"] == "nahw"][0]
    check("٢ النحو من غير درجات", nahw["cur"] is None, b)
    fiqh = [r for r in b["rows"] if r["sid"] == "fiqh"][0]
    check("٢ الفقه حالي", fiqh["cur"] == 90, b)
    txt = plus.target_mix_text(plus.load())
    check("٢ نص النصيب", "56% من مجموعك" in txt, txt)
    check("٢ نص تحذير", "لوحده" in txt, txt)
    check("٢ نص من غير درجات", "مواد بهدف من غير درجات" in txt, txt)

    # ---------- ٣) توزيع متوازن وكل مادة ليها درجات
    st = plus.load()
    st["targets"] = {"fiqh": 80, "nahw": 80}
    st["grades"] = {"fiqh": [{"s": 16, "m": 20, "w": 1, "t": "اختبار", "d": t.isoformat()}],
                    "nahw": [{"s": 15, "m": 20, "w": 1, "t": "اختبار", "d": t.isoformat()}]}
    plus.save(st)
    b = plus.target_mix_rows(plus.load())
    check("٣ متوازن", all(r["share"] == 50 for r in b["rows"]), b)
    txt = plus.target_mix_text(plus.load())
    check("٣ نص متوازن", "التوزيع متوازن" in txt, txt)

    # ---------- ٤) المزاج: مفيش تسجيل
    b = plus.mood_mix_rows(60, plus.load())
    check("٤ فاضي", b["rows"] == [], b)
    txt = plus.mood_mix_text(60, plus.load())
    check("٤ نص", "لسه ما سجلتش طاقتك" in txt, txt)

    # ---------- ٥) مزاج على أيام مختلفة
    st = plus.load()
    # نختار يومين مختلفين في الأسبوع جوه النافذة
    d1 = t - dt.timedelta(days=(t.weekday() - 0) % 7 or 7)
    d2 = t - dt.timedelta(days=(t.weekday() - 6) % 7 or 7)
    st["mood"] = {d1.isoformat(): 2, d2.isoformat(): 5}
    plus.save(st)
    b = plus.mood_mix_rows(60, plus.load())
    check("٥ صفين", len(b["rows"]) == 2, b)
    check("٥ الأوطى الأول", b["rows"][0]["avg"] == 2.0, b)
    check("٥ الأعلى الآخر", b["rows"][-1]["avg"] == 5.0, b)
    check("٥ الأسماء", b["rows"][0]["name"] in plus.WEEKDAYS_AR, b)
    txt = plus.mood_mix_text(60, plus.load())
    check("٥ نص أوطى", "أوطى يوم" in txt, txt)
    check("٥ نص أعلى", "أعلى يوم" in txt, txt)

    # ---------- ٦) بره النافذة
    st = plus.load()
    st["mood"] = {(t - dt.timedelta(days=200)).isoformat(): 5}
    plus.save(st)
    check("٦ بره النافذة", plus.mood_mix_rows(60, plus.load())["rows"] == [],
          plus.mood_mix_rows(60, plus.load()))

    # ---------- ٧) الأوامر شغالة
    for cmd in ("/targetmix", "/moodmix"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, res is not None and isinstance(res[0], str) and res[0], res)
    res = plus.handle_command("/help")
    h = res[0] if res else ""
    for cmd in ("/targetmix", "/moodmix"):
        check("الدليل فيه %s" % cmd, cmd in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
