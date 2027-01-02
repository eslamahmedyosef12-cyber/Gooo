#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /prefcheck (فحص إعداداتك) + /examvgrade (امتحانك مقابل درجاتك) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-pc-")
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

    # ---------- ١) كله مظبوط
    rows = plus.pref_check_rows(plus.load())
    check("١ تلات مواد", len(rows) == 3, rows)
    check("١ ولا واحدة مخفية", all(not r["hide"] for r in rows), rows)
    check("١ التنبيهات شغالة", all(r["remind"] for r in rows), rows)
    txt = plus.pref_check_text(plus.load())
    check("١ نص", "فحص إعداداتك" in txt, txt)

    # ---------- ٢) مادة مخفية + مادة من غير هدف
    st = plus.load()
    st["prefs"] = {"nahw": {"hide": True}, "fiqh": {"goal": 2, "remind": False}}
    plus.save(st)
    rows = plus.pref_check_rows(plus.load())
    nahw = [r for r in rows if r["sid"] == "nahw"][0]
    fiqh = [r for r in rows if r["sid"] == "fiqh"][0]
    check("٢ نخفي النحو", nahw["hide"] is True, rows)
    check("٢ الفقه هدفه", fiqh["goal"] == 2, rows)
    check("٢ تنبيه الفقه مقفول", fiqh["remind"] is False, rows)
    txt = plus.pref_check_text(plus.load())
    check("٢ نص مخفية", "مخفية:" in txt and "النحو" in txt, txt)
    check("٢ نص مقفولة", "تنبيهاتها مقفولة" in txt, txt)
    check("٢ نص من غير هدف", "من غير هدف" in txt, txt)
    check("٢ نص أمر الهدف", "/goal hadith 3" in txt, txt)

    # ---------- ٣) امتحان مقابل درجات: مفيش بيانات
    check("٣ فاضي", plus.exam_vs_grade_rows(plus.load()) == [], plus.exam_vs_grade_rows(plus.load()))
    txt = plus.exam_vs_grade_text(plus.load())
    check("٣ نص", "محتاج امتحان مسجل" in txt, txt)

    # ---------- ٤) امتحان أقل من الدرجات اليومية
    st = plus.load()
    st["exam_results"] = {"fiqh": [{"d": t.isoformat(), "s": 12, "m": 20}]}
    st["grades"] = {"fiqh": [{"s": 18, "m": 20, "w": 1, "t": "اختبار", "d": t.isoformat()},
                             {"s": 17, "m": 20, "w": 1, "t": "واجب", "d": t.isoformat()}]}
    plus.save(st)
    rows = plus.exam_vs_grade_rows(plus.load())
    check("٤ صف واحد", len(rows) == 1, rows)
    check("٤ الامتحان", abs(rows[0]["exam"] - 60.0) < 0.01, rows)
    check("٤ اليومي", abs(rows[0]["daily"] - 87.5) < 0.01, rows)
    check("٤ الفرق سالب", rows[0]["diff"] < 0, rows)
    txt = plus.exam_vs_grade_text(plus.load())
    check("٤ نص النزول", "بتنزل تحت ضغط الامتحان" in txt, txt)
    check("٤ نص السهم", "⬇️" in txt, txt)

    # ---------- ٥) امتحان أعلى من الدرجات
    st = plus.load()
    st["exam_results"] = {"fiqh": [{"d": t.isoformat(), "s": 19, "m": 20}]}
    st["grades"] = {"fiqh": [{"s": 10, "m": 20, "w": 1, "t": "اختبار", "d": t.isoformat()}]}
    plus.save(st)
    rows = plus.exam_vs_grade_rows(plus.load())
    check("٥ الفرق موجب", rows[0]["diff"] > 0, rows)
    txt = plus.exam_vs_grade_text(plus.load())
    check("٥ نص العلو", "بتعلى في الامتحانات" in txt, txt)

    # ---------- ٦) مادة درجاتها من غير امتحان مش بتظهر
    st = plus.load()
    st["grades"] = {"nahw": [{"s": 15, "m": 20, "w": 1, "t": "اختبار", "d": t.isoformat()}]}
    plus.save(st)
    rows = plus.exam_vs_grade_rows(plus.load())
    check("٦ النحو مش موجود", all(r["sid"] != "nahw" for r in rows), rows)

    # ---------- ٧) الأوامر شغالة
    for cmd in ("/prefcheck", "/examvgrade"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, res is not None and isinstance(res[0], str) and res[0], res)
    res = plus.handle_command("/help")
    h = res[0] if res else ""
    for cmd in ("/prefcheck", "/examvgrade"):
        check("الدليل فيه %s" % cmd, cmd in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
