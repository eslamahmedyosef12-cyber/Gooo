#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /commitment (التزامك) + /dayload (حمل النهارده) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-cm-")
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
        {"k": "nahw", "n": "النحو", "items": [{"t": "المرفوعات"}]},
    ])
    t = plus.now_local().date()

    # ---------- ١) مفيش أهداف
    d = plus.commitment_board(plus.load())
    check("١ هدف اليوم الافتراضي", d["goal_day"] == 1, d)
    check("١ هدف الأسبوع صفر", d["goal_week"] == 0, d)
    txt = plus.commitment_text(plus.load())
    check("١ نص أسبوع", "/wgoal" in txt, txt)

    # ---------- ٢) أهداف متحددة
    plus.set_daily_goal_files(2, plus.load())
    st = plus.load()
    plus.set_files_week_goal(6, st)
    d = plus.commitment_board(plus.load())
    check("٢ هدف اليوم", d["goal_day"] == 2, d)
    check("٢ هدف الأسبوع", d["goal_week"] == 6, d)
    check("٢ مفيش إنجاز", d["done_day"] == 0 and d["done_week"] == 0, d)
    txt = plus.commitment_text(plus.load())
    check("٢ نص فاضل", "فاضل <b>2</b> ملف" in txt, txt)

    # ---------- ٣) ملف خلص النهارده
    st = plus.load()
    st.setdefault("items", {}).setdefault(plus.key("fiqh", "الوضوء"), {})["done"] = t.isoformat()
    plus.save(st)
    d = plus.commitment_board(plus.load())
    check("٣ النهارده", d["done_day"] == 1, d)
    check("٣ الأسبوع", d["done_week"] == 1, d)

    # ---------- ٤) ملف قديم بيحسب في الأسبوع بس
    st = plus.load()
    st.setdefault("items", {}).setdefault(plus.key("nahw", "المرفوعات"), {})["done"] = \
        (t - dt.timedelta(days=40)).isoformat()
    plus.save(st)
    d = plus.commitment_board(plus.load())
    check("٤ النهارده زي ما هو", d["done_day"] == 1, d)
    check("٤ الأسبوع زي ما هو", d["done_week"] == 1, d)

    # ---------- ٥) هدف اليوم اتحقق
    txt = plus.commitment_text(plus.load())
    check("٥ نص خلص", "فاضل <b>1</b> ملف" in txt, txt)
    st = plus.load()
    st.setdefault("items", {}).setdefault(plus.key("fiqh", "الصلاة"), {})["done"] = t.isoformat()
    plus.save(st)
    txt = plus.commitment_text(plus.load())
    check("٥ نص تمام", "خلصت هدف اليوم" in txt, txt)

    # ---------- ٦) حمل النهارده فاضي
    d2 = plus.day_load(plus.load())
    check("٦ مفيش ملفات", d2["items"] == [], d2)
    check("٦ نص", "مفيش ملفات مظبوطة" in plus.day_load_text(plus.load()), plus.day_load_text(plus.load()))

    # ---------- ٧) خطة النهارده
    st = plus.load()
    st.setdefault("plan_assigned", {})
    st["plan_assigned"][plus.key("fiqh", "الزكاة")] = t.isoformat()
    st["plan_assigned"][plus.key("nahw", "المرفوعات")] = t.isoformat()
    st["plan_assigned"][plus.key("fiqh", "الوضوء")] = (t - dt.timedelta(days=1)).isoformat()
    plus.save(st)
    d2 = plus.day_load(plus.load())
    check("٧ ملفين النهارده", len(d2["items"]) == 2, d2)
    check("٧ خلص واحد", d2["done"] == 1 and len(d2["left"]) == 1, d2)
    check("٧ الفاضل الزكاة", d2["left"] and d2["left"][0]["title"] == "الزكاة", d2)
    txt = plus.day_load_text(plus.load())
    check("٧ نص الخطة", "الخطة: <b>2</b> ملف" in txt, txt)

    # ---------- ٨) الوقت المتوقع
    st = plus.load()
    st["sessions_log"] = [{"ts": "2027-01-01T10:00:00", "min": 30},
                          {"ts": "2027-01-01T11:00:00", "min": 10}]
    plus.save(st)
    d2 = plus.day_load(plus.load())
    check("٨ المتوسط", d2["avg_min"] == 20, d2)
    check("٨ التوقع", d2["eta"] == 20, d2)
    check("٨ نص الدقايق", "20</b> دقيقة" in plus.day_load_text(plus.load()), plus.day_load_text(plus.load()))

    # ---------- ٩) الأوامر متسجلة
    for cmd in ("/commitment", "/dayload"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, res is not None and isinstance(res[0], str) and res[0], res)
    res = plus.handle_command("/help")
    h = res[0] if res else ""
    for cmd in ("/commitment", "/dayload"):
        check("الدليل فيه %s" % cmd, cmd in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
