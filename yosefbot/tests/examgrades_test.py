#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examgrades (درجاتك قبل الامتحانات) + /mbcover (غلطات الامتحانات) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-gc-")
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
    check("١ فاضي", plus.grade_cover_rows(plus.load()) == [], plus.grade_cover_rows(plus.load()))
    check("١ نص", "مفيش امتحانات جاية" in plus.grade_cover_text(plus.load()), plus.grade_cover_text(plus.load()))
    check("١ غلطات فاضي", plus.mb_cover(plus.load()) == [], plus.mb_cover(plus.load()))

    # ---------- ٢) امتحان من غير درجات
    plus.set_exam("fiqh", (t + dt.timedelta(days=4)).isoformat())
    rows = plus.grade_cover_rows(plus.load())
    check("٢ صف واحد", len(rows) == 1, rows)
    check("٢ مفيش درجات", rows and rows[0]["n_grades"] == 0, rows)
    txt = plus.grade_cover_text(plus.load())
    check("٢ نص تحذير", "مفيش درجات مسجلة" in txt, txt)

    # ---------- ٣) درجة مسجلة تحت الهدف
    plus.set_target("fiqh", 90, plus.load())
    plus.add_grade("fiqh", "14/20", "اختبار", plus.load())
    rows = plus.grade_cover_rows(plus.load())
    r = rows[0] if rows else {}
    check("٣ الدرجة", r.get("n_grades") == 1 and r.get("last") == 70, r)
    check("٣ الهدف", r.get("target") == 90, r)
    txt = plus.grade_cover_text(plus.load())
    check("٣ نص ناقص", "ناقصك 20 عن هدفك" in txt, txt)

    # ---------- ٤) فوق الهدف
    plus.add_grade("fiqh", "20/20", "اختبار", plus.load())
    txt = plus.grade_cover_text(plus.load())
    check("٤ نص فوق", "فوق هدفك" in txt, txt)

    # ---------- ٥) غلطات على مواد الامتحانات
    st = plus.load()
    bank = st.setdefault("mistake_bank", [])
    bank.append({"sid": "fiqh", "what": "غلطة قديمة",
                 "d": (t - dt.timedelta(days=20)).isoformat(), "note": "", "fixed": ""})
    bank.append({"sid": "fiqh", "what": "غلطة جديدة",
                 "d": (t - dt.timedelta(days=2)).isoformat(), "note": "", "fixed": ""})
    bank.append({"sid": "nahw", "what": "مادة مش امتحان",
                 "d": t.isoformat(), "note": "", "fixed": ""})
    plus.save(st)
    rows = plus.mb_cover(plus.load())
    check("٥ صف واحد", len(rows) == 1, rows)
    r = rows[0] if rows else {}
    check("٥ العدد", r.get("open") == 2, r)
    check("٥ القديم", r.get("old") == 1, r)
    txt = plus.mb_cover_text(plus.load())
    check("٥ نص العدد", "<b>2</b> غلطة" in txt, txt)
    check("٥ نص القديم", "قديمة" in txt, txt)
    check("٥ النحو برّا", "النحو" not in txt, txt)

    # ---------- ٦) امتحان عدّى مش بيتحسب
    plus.set_exam("fiqh", (t - dt.timedelta(days=1)).isoformat())
    check("٦ الدرجات فاضية", plus.grade_cover_rows(plus.load()) == [], plus.grade_cover_rows(plus.load()))
    check("٦ الغلطات فاضية", plus.mb_cover(plus.load()) == [], plus.mb_cover(plus.load()))

    # ---------- ٧) الأوامر متسجلة
    for cmd in ("/examgrades", "/mbcover"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, res is not None and isinstance(res[0], str) and res[0], res)
    res = plus.handle_command("/help")
    h = res[0] if res else ""
    for cmd in ("/examgrades", "/mbcover"):
        check("الدليل فيه %s" % cmd, cmd in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
