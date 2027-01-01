#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /itemsweek (إنجاز الأسبوع لكل مادة) + /weekendplan (خطة الويكند) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-iw-")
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
    ])
    t = plus.now_local().date()

    # ---------- ١) مفيش إنجاز
    rows = plus.items_week_rows(plus.load())
    check("١ مادتين", len(rows) == 2, rows)
    check("١ صفر", all(r["week"] == 0 for r in rows), rows)
    txt = plus.items_week_text(plus.load())
    check("١ نص صفر", "خلصت <b>0</b> ملف" in txt, txt)

    # ---------- ٢) إنجاز الأسبوع
    st = plus.load()
    st.setdefault("items", {})
    st["items"][plus.key("fiqh", "الوضوء")] = {"done": t.isoformat(), "reviews": 0,
                                               "next": "", "saved": False}
    st["items"][plus.key("fiqh", "الصلاة")] = {"done": (t - dt.timedelta(days=2)).isoformat(),
                                               "reviews": 0, "next": "", "saved": False}
    st["items"][plus.key("nahw", "المرفوعات")] = {"done": (t - dt.timedelta(days=30)).isoformat(),
                                                  "reviews": 0, "next": "", "saved": False}
    plus.save(st)
    rows = plus.items_week_rows(plus.load())
    fiqh = [r for r in rows if r["k"] == "fiqh"][0]
    nahw = [r for r in rows if r["k"] == "nahw"][0]
    check("٢ الفقه", fiqh["week"] == 2, fiqh)
    check("٢ النحو القديم برّا", nahw["week"] == 0, nahw)
    check("٢ الترتيب", rows[0]["k"] == "fiqh", rows)
    txt = plus.items_week_text(plus.load())
    check("٢ نص الإجمالي", "خلصت <b>2</b> ملف" in txt, txt)
    check("٢ نص محتاجة لفتة", "محتاجة لفتة" in txt, txt)

    # ---------- ٣) خطة الويكند: مفيش فاضل
    st = plus.load()
    for title in ("الزكاة", "المنصوبات"):
        st["items"][plus.key("fiqh", title)] = {"done": t.isoformat(), "reviews": 0,
                                                "next": "", "saved": False}
        st["items"][plus.key("nahw", title)] = {"done": t.isoformat(), "reviews": 0,
                                                "next": "", "saved": False}
    plus.save(st)
    p = plus.weekend_plan(plus.load())
    check("٣ مفيش فاضل", p["total"] == 0, p)
    check("٣ نص", "مفيش ملفات فاضلة" in plus.weekend_plan_text(plus.load()),
          plus.weekend_plan_text(plus.load()))

    # ---------- ٤) خطة الويكند بملفات
    st = plus.load()
    for title in ("الزكاة", "المنصوبات"):
        st["items"][plus.key("fiqh", title)]["done"] = ""
        st["items"][plus.key("nahw", title)]["done"] = ""
    plus.save(st)
    p = plus.weekend_plan(plus.load())
    check("٤ أيام ويكند", len(p["days"]) >= 1, p)
    check("٤ الإجمالي", p["total"] == 2, p)
    check("٤ في اليوم", p["per_day"] >= 1, p)
    check("٤ مغطّي", p["covered"] == 2 and p["left_after"] == 0, p)
    txt = plus.weekend_plan_text(plus.load())
    check("٤ نص الفاضل", "فاضل <b>2</b> ملف" in txt, txt)
    check("٤ نص الأيام", "📌" in txt, txt)

    # ---------- ٥) الوقت المتوقع من الجلسات
    st = plus.load()
    st["sessions_log"] = [{"ts": "2027-01-01T10:00:00", "min": 20}]
    plus.save(st)
    p = plus.weekend_plan(plus.load())
    check("٥ المتوسط", p["avg"] == 20, p)
    check("٥ نص الدقايق", "دقيقة في اليوم" in plus.weekend_plan_text(plus.load()),
          plus.weekend_plan_text(plus.load()))

    # ---------- ٦) الأوامر متسجلة
    for cmd in ("/itemsweek", "/weekendplan"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, res is not None and isinstance(res[0], str) and res[0], res)
    res = plus.handle_command("/help")
    h = res[0] if res else ""
    for cmd in ("/itemsweek", "/weekendplan"):
        check("الدليل فيه %s" % cmd, cmd in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
