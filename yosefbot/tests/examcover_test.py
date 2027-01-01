#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examcover (تغطية الاستعداد) + /weekintent (نية الأسبوع) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-ec-")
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

    # ---------- ١) مفيش امتحانات
    check("١ فاضي", plus.exam_cover_rows(plus.load()) == [], plus.exam_cover_rows(plus.load()))
    check("١ نص", "مفيش امتحانات جاية" in plus.exam_cover_text(plus.load()),
          plus.exam_cover_text(plus.load()))

    # ---------- ٢) امتحان من غير حاجة
    plus.set_exam("fiqh", (t + dt.timedelta(days=4)).isoformat())
    rows = plus.exam_cover_rows(plus.load())
    r = rows[0] if rows else {}
    check("٢ صف واحد", len(rows) == 1, rows)
    check("٢ ملفات صفر", r.get("files_pct") == 0, r)
    check("٢ نواقص", sorted(r.get("missing") or []) == sorted(["درجات", "ملاحظات"]), r)
    check("٢ الشنطة منفصلة", r.get("kit_left", 0) > 0, r)
    check("٢ الاستعداد", r.get("score") == 0, r)
    txt = plus.exam_cover_text(plus.load())
    check("٢ نص ناقص", "ناقص:" in txt, txt)

    # ---------- ٣) ملفات ودرجات وملاحظة
    st = plus.load()
    st.setdefault("items", {})
    st["items"][plus.key("fiqh", "الوضوء")] = {"done": t.isoformat(), "reviews": 0,
                                               "next": "", "saved": False}
    st.setdefault("notes", {})[plus.key("fiqh", "الصلاة")] = "شروط الصلاة"
    plus.save(st)
    plus.add_grade("fiqh", "16/20", "اختبار", plus.load())
    rows = plus.exam_cover_rows(plus.load())
    r = rows[0] if rows else {}
    check("٣ الملفات", r.get("files_pct") == 50, r)
    check("٣ الدرجات", r.get("grades") == 1, r)
    check("٣ الملاحظات", r.get("notes") == 1, r)
    check("٣ مفيش نواقص", r.get("missing") == [], r)
    check("٣ الاستعداد", r.get("score") == 50, r)
    txt = plus.exam_cover_text(plus.load())
    check("٣ نص متغطي", "كله متغطي" in txt, txt)

    # ---------- ٤) شنطة ناقصة تنقص الاستعداد
    st = plus.load()
    st.setdefault("exam_kit", [])
    st["exam_kit"].append({"t": "قلم", "done": False})
    plus.save(st)
    rows = plus.exam_cover_rows(plus.load())
    r = rows[0] if rows else {}
    check("٤ شنطة", r.get("kit_left") == 1, r)
    check("٤ الاستعداد زي ما هو", r.get("score") == 50, r)
    check("٤ نص الشنطة", "شنطة:" in plus.exam_cover_text(plus.load()), plus.exam_cover_text(plus.load()))

    # ---------- ٥) نية الأسبوع
    check("٥ مفيش نية", plus.week_intent(plus.load()) == "", plus.week_intent(plus.load()))
    check("٥ نص", "مفيش نية متحددة" in plus.week_intent_text(plus.load()),
          plus.week_intent_text(plus.load()))
    msg = plus.set_week_intent("أخلص الفقه وأراجع النحو", plus.load())
    check("٥ اتحددت", "أخلص الفقه" in msg, msg)
    check("٥ محفوظة", plus.week_intent(plus.load()) == "أخلص الفقه وأراجع النحو",
          plus.week_intent(plus.load()))
    txt = plus.week_intent_text(plus.load())
    check("٥ نص النية", "أخلص الفقه" in txt, txt)
    check("٥ في المدرب", "نية الأسبوع" in plus.coach_text(plus.load()), plus.coach_text(plus.load()))
    msg = plus.set_week_intent("", plus.load())
    check("٥ اتمسحت", plus.week_intent(plus.load()) == "", msg)

    # ---------- ٦) الأوامر متسجلة
    for cmd in ("/examcover", "/weekintent"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, res is not None and isinstance(res[0], str) and res[0], res)
    res = plus.handle_command("/help")
    h = res[0] if res else ""
    for cmd in ("/examcover", "/weekintent"):
        check("الدليل فيه %s" % cmd, cmd in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
