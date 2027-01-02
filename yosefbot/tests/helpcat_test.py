#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /helpcat (أقسام الأوامر) + /examsoon (امتحانك الجاي) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-hc-")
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

    # ---------- ١) أقسام الأوامر
    rows = plus.help_cat_rows()
    check("١ فيه أقسام", len(rows) >= 2, len(rows))
    check("١ العدد متزايد", rows[0]["i"] == 1, rows[:2])
    check("١ عدد الأوامر", rows[0]["n"] >= 1, rows[:2])
    txt = plus.help_cat_text()
    check("١ نص", "أقسام الأوامر" in txt, txt)
    check("١ نص الأمر", "/helpcat 3" in txt, txt)

    # ---------- ٢) قسم واحد
    txt = plus.help_cat_text(1)
    title = plus.HELP_GROUPS[0][0]
    check("٢ عنوان القسم", str(title) in txt, txt)
    first_cmd = plus.HELP_GROUPS[0][1][0][0]
    check("٢ أول أمر", first_cmd in txt, txt)

    # ---------- ٣) قسم مش موجود + رقم غلط
    check("٣ قسم غلط", "مفيش قسم بالرقم ده" in plus.help_cat_text(999), plus.help_cat_text(999))
    check("٣ رقم مش رقم", "اكتب رقم القسم" in plus.help_cat_text("abc"),
          plus.help_cat_text("abc"))

    # ---------- ٤) امتحانك الجاي: مفيش امتحانات
    check("٤ مفيش", plus.exam_soon(plus.load()) is None, plus.exam_soon(plus.load()))
    txt = plus.exam_soon_text(plus.load())
    check("٤ نص", "مفيش امتحانات مسجلة" in txt, txt)

    # ---------- ٥) امتحان بعد ٣ أيام
    st = plus.load()
    st["exams"] = {"fiqh": (t + dt.timedelta(days=3)).isoformat()}
    plus.save(st)
    b = plus.exam_soon(plus.load())
    check("٥ موجود", b is not None, b)
    check("٥ المادة", b["k"] == "fiqh", b)
    check("٥ الأيام", b["days"] == 3, b)
    check("٥ الملفات", b["files"] == 3, b)
    check("٥ الأول", b["first"] == "الوضوء", b)
    txt = plus.exam_soon_text(plus.load())
    check("٥ نص", "امتحانك الجاي" in txt, txt)
    check("٥ نص فاضل", "فاضل <b>3</b> ملف" in txt, txt)
    check("٥ نص في اليوم", "ملف في اليوم" in txt, txt)
    check("٥ نص مفيش درجات", "مفيش درجات مسجلة" in txt, txt)

    # ---------- ٦) بدرجات وإنجاز
    st = plus.load()
    st["items"] = {plus.key("fiqh", "الوضوء"): {"done": t.isoformat()}}
    st["grades"] = {"fiqh": [{"s": 16, "m": 20, "w": 1, "t": "اختبار", "d": t.isoformat()}]}
    plus.save(st)
    b = plus.exam_soon(plus.load())
    check("٦ الملفات", b["files"] == 2, b)
    check("٦ الدرجات", b["grades"] == 1, b)
    txt = plus.exam_soon_text(plus.load())
    check("٦ نص الدرجة", "متوسط درجاتك" in txt, txt)
    check("٦ نص الإنجاز", "إنجازك في المادة" in txt, txt)

    # ---------- ٧) امتحان عدّى مش بيتحسب
    st = plus.load()
    st["exams"] = {"fiqh": (t - dt.timedelta(days=1)).isoformat(),
                   "nahw": (t + dt.timedelta(days=5)).isoformat()}
    plus.save(st)
    b = plus.exam_soon(plus.load())
    check("٧ العدّى اتشال", b["k"] == "nahw", b)

    # ---------- ٨) الأوامر شغالة
    for cmd in ("/helpcat", "/helpcat 1", "/examsoon"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, res is not None and isinstance(res[0], str) and res[0], res)
    res = plus.handle_command("/help")
    h = res[0] if res else ""
    for cmd in ("/helpcat", "/examsoon"):
        check("الدليل فيه %s" % cmd, cmd in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
