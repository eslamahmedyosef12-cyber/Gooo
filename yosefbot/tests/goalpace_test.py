#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /goalpace (وتيرة هدف الأسبوع) + /notespack (حزمة الملاحظات) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-gp-")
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
    t = plus.now_local().date()

    # ---------- ١) مفيش هدف أسبوعي
    d = plus.goal_pace_week(plus.load())
    check("١ صفر", d["goal"] == 0, d)
    txt = plus.goal_pace_week_text(plus.load())
    check("١ نص", "مفيش هدف أسبوعي" in txt, txt)
    check("١ الأمر", "/wgoal 10" in txt, txt)

    # ---------- ٢) هدف بدون إنجاز
    plus.set_files_week_goal(6, plus.load())
    d = plus.goal_pace_week(plus.load())
    check("٢ الهدف", d["goal"] == 6, d)
    check("٢ مفيش إنجاز", d["done"] == 0, d)
    check("٢ الناقص", d["need"] == 6, d)
    check("٢ في اليوم", d["per_day"] is not None and d["per_day"] >= 1, d)
    txt = plus.goal_pace_week_text(plus.load())
    check("٢ نص الناقص", "فاضل <b>6</b> ملف" in txt, txt)

    # ---------- ٣) إنجاز النهارده
    st = plus.load()
    st.setdefault("items", {}).setdefault(plus.key("fiqh", "الوضوء"), {})["done"] = t.isoformat()
    plus.save(st)
    d = plus.goal_pace_week(plus.load())
    check("٣ الإنجاز", d["done"] == 1, d)
    check("٣ الناقص", d["need"] == 5, d)

    # ---------- ٤) الهدف اتحقق
    plus.set_files_week_goal(1, plus.load())
    d = plus.goal_pace_week(plus.load())
    check("٤ خلص", d["need"] == 0, d)
    check("٤ نص خلص", "خلصت هدف الأسبوع" in plus.goal_pace_week_text(plus.load()),
          plus.goal_pace_week_text(plus.load()))

    # ---------- ٥) حزمة الملاحظات فاضية
    d2 = plus.notes_pack(plus.load())
    check("٥ صفر", d2["cards"] == 0, d2)
    check("٥ نص", "مفيش ملاحظات مسجلة" in plus.notes_pack_text(plus.load()),
          plus.notes_pack_text(plus.load()))

    # ---------- ٦) حزمة الملاحظات مليانة
    st = plus.load()
    st.setdefault("notes", {})
    st["notes"][plus.key("fiqh", "الوضوء")] = "شروط"
    st["notes"][plus.key("fiqh", "الصلاة")] = "أركان"
    st["notes"][plus.key("nahw", "المرفوعات")] = "الفاعل"
    st.setdefault("notes_srs", {})
    st["notes_srs"][plus.key("fiqh", "الوضوء")] = {
        "due": (t - dt.timedelta(days=20)).isoformat(), "reps": 0, "last": ""}
    st["notes_srs"][plus.key("nahw", "المرفوعات")] = {
        "due": t.isoformat(), "reps": 1, "last": ""}
    plus.save(st)
    d2 = plus.notes_pack(plus.load())
    check("٦ العدد", d2["cards"] == 3, d2)
    check("٦ المستحق", d2["due"] == 3, d2)  # التالتة من غير موعد = مستحقة النهارده
    check("٦ المتأخر", d2["old"] == 1, d2)
    check("٦ التوزيع", d2["subs"] and d2["subs"][0]["count"] == 2, d2)
    txt = plus.notes_pack_text(plus.load())
    check("٦ نص العدد", "عندك <b>3</b> ملاحظة" in txt, txt)
    check("٦ نص المتأخر", "متأخرة" in txt, txt)
    check("٦ نص التوزيع", "الفقه" in txt, txt)

    # ---------- ٧) الأوامر متسجلة
    for cmd in ("/goalpace", "/notespack"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, res is not None and isinstance(res[0], str) and res[0], res)
    res = plus.handle_command("/help")
    h = res[0] if res else ""
    for cmd in ("/goalpace", "/notespack"):
        check("الدليل فيه %s" % cmd, cmd in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
