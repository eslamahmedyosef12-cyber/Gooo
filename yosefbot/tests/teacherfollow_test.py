#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /teacherfollow و /sleepgrades في البوت الخاص."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-tf-")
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
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}]},
    ])
    st = plus.load()

    txt = plus.teacher_follow_text(st)
    check("فاضي بيقول مفيش", "مفيش أسئلة مفتوحة" in txt, txt[:120])

    plus.doubt_add("fiqh", "إزاي أحسب نصيب الأم؟", st=st)
    plus.doubt_add("fiqh", "السهو في الصلاة", st=plus.load())
    plus.tnote_add("alg", "ركز على المعادلات التربيعية", st=plus.load())
    st = plus.load()
    rows = plus.teacher_follow(st)
    check("المادتين ظهروا", len(rows) == 2, [r["sid"] for r in rows])
    check("الفقه الأول (أسئلة أكتر)", rows[0]["sid"] == "fiqh", [r["sid"] for r in rows])
    check("عدد الأسئلة صح", rows[0]["doubts"] == 2, rows[0])
    check("ملاحظة المدرس موجودة", bool(rows[1]["notes"]), rows[1])

    plus.class_add("الخميس", 2, "fiqh", st=plus.load())
    st = plus.load()
    rows = plus.teacher_follow(st)
    fiqh = [r for r in rows if r["sid"] == "fiqh"][0]
    check("فيه حصة للفقه", fiqh["slot"] is not None, fiqh["slot"])
    check("الحصة رقم 2", int(fiqh["slot"]["p"]) == 2, fiqh["slot"])

    txt = plus.teacher_follow_text(st)
    check("بيعرض كلام المدرس", "التربيعية" in txt, txt[:400])
    check("بيعرض أقرب حصة", "أقرب حصة" in txt, txt[:400])

    txt = plus.sleep_grades_text(plus.load())
    check("من غير درجات بيقول محتاج", "محتاج درجتين" in txt, txt[:120])

    d0 = dt.date.fromisoformat(plus.today())
    days = [(d0.isoformat(), "6.0", "10/20"),
            ((d0 - dt.timedelta(days=1)).isoformat(), "8.5", "18/20"),
            ((d0 - dt.timedelta(days=2)).isoformat(), "9.0", "19/20"),
            ((d0 - dt.timedelta(days=3)).isoformat(), "5.0", "9/20")]
    for day, hrs, g in days:
        plus.add_sleep(hrs, st=plus.load(), day=day)
        plus.add_grade("fiqh", g, name="اختبار", st=plus.load())
    st = plus.load()
    rows_g = st.get("grades") or {}
    for i, r in enumerate(rows_g.get("fiqh") or []):
        r["d"] = days[i][0]
    plus.save(st)

    st = plus.load()
    got = plus.sleep_grades(st)
    check("لقى درجات ليها نوم", len(got) == 4, len(got))
    txt = plus.sleep_grades_text(st)
    check("فيه تقسيم بالباكيتس", "نوم قليل" in txt, txt[:400])
    check("بيقول الفرق", ("أعلى بـ" in txt) or ("الفرق بسيط" in txt) or ("مش هو الفرق" in txt), txt[:400])
    check("بيقول أعلى درجة", "أعلى:" in txt, txt[:400])

    res = plus.handle_command("/teacherfollow")
    check("الأمر بيرجع نص", bool(res and res[0]), (res[0][:80] if res else ""))
    res2 = plus.handle_command("/sleepgrades")
    check("أمر النوم بيرجع نص", bool(res2 and res2[0]), (res2[0][:80] if res2 else ""))

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات متابعة المدرس والنوم والدرجات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
