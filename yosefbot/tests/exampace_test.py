#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /exampace (امتحاناتك الجاية) + /gradeconsist (ثبات درجاتك) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-ep-")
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

    # ---------- ١) مفيش امتحانات
    rows = plus.exam_pace_rows(plus.load())
    check("١ فاضي", rows == [], rows)
    txt = plus.exam_pace_text(plus.load())
    check("١ العنوان", "امتحاناتك الجاية" in txt, txt[:80])
    check("١ مفيش", "مفيش امتحانات جاية" in txt, txt)

    # ---------- ٢) امتحان جاي بملفات مفتوحة
    st = plus.load()
    st.setdefault("exams", {})["fiqh"] = (t + dt.timedelta(days=5)).isoformat()
    st.setdefault("items", {})["fiqh::الوضوء"] = {"done": t.isoformat()}
    plus.save(st)
    rows = plus.exam_pace_rows(plus.load())
    check("٢ صف واحد", len(rows) == 1, rows)
    r = rows[0]
    check("٢ الاسم", r["n"] == "الفقه", r)
    check("٢ الأيام", r["days"] == 5, r)
    check("٢ الإجمالي", r["total"] == 3, r)
    check("٢ خلص", r["done"] == 1, r)
    check("٢ فاضل", r["pending"] == 2, r)
    check("٢ في اليوم", r["per_day"] == 1, r)
    txt = plus.exam_pace_text(plus.load())
    check("٢ النص", "فاضل" in txt and "خلصت" in txt, txt)
    check("٢ السرعة", "ملف واحد في اليوم" in txt or "ملف في اليوم" in txt, txt)

    # ---------- ٣) امتحان قريب محتاج تسريع + امتحان فات
    st = plus.load()
    st["exams"]["nahw"] = (t + dt.timedelta(days=1)).isoformat()
    st["exams"]["fiqh"] = (t + dt.timedelta(days=2)).isoformat()
    st["exams"]["old"] = (t - dt.timedelta(days=3)).isoformat()
    plus.save(st)
    rows = plus.exam_pace_rows(plus.load())
    check("٣ الفات بره", all(r["sid"] != "old" for r in rows), rows)
    check("٣ ترتيب الأيام", rows[0]["days"] <= rows[-1]["days"], rows)
    by = {r["sid"]: r for r in rows}
    check("٣ في اليوم النحو", by["nahw"]["per_day"] == 1, by["nahw"])
    check("٣ في اليوم الفقه", by["fiqh"]["per_day"] == 1, by["fiqh"])
    txt = plus.exam_pace_text(plus.load())
    check("٣ بكرة", "بكرة" in txt, txt)

    # ---------- ٤) ضغط حقيقي
    st = plus.load()
    st["exams"]["fiqh"] = (t + dt.timedelta(days=1)).isoformat()
    plus.save(st)
    by = {r["sid"]: r for r in plus.exam_pace_rows(plus.load())}
    check("٤ ضغط", by["fiqh"]["per_day"] == 2, by["fiqh"])
    txt = plus.exam_pace_text(plus.load())
    check("٤ تحذير", "محتاج تسريع" in txt, txt)

    # ---------- ٥) ثبات الدرجات — قليل
    rows = plus.grade_consist_rows(plus.load())
    check("٥ فاضي", rows == [], rows)
    txt = plus.grade_consist_text(plus.load())
    check("٥ العنوان", "ثبات درجاتك" in txt, txt[:80])
    check("٥ محتاج درجتين", "درجتين" in txt, txt)

    # ---------- ٦) مادة ثابتة ومادة بتتقلب
    st = plus.load()
    st.setdefault("grades", {})["nahw"] = [
        {"s": 18, "m": 20, "w": 1, "t": "شهري", "d": t.isoformat()},
        {"s": 18, "m": 20, "w": 1, "t": "شهري", "d": t.isoformat()},
    ]
    st.setdefault("grades", {})["fiqh"] = [
        {"s": 20, "m": 20, "w": 1, "t": "شهري", "d": t.isoformat()},
        {"s": 10, "m": 20, "w": 1, "t": "شهري", "d": t.isoformat()},
    ]
    plus.save(st)
    rows = plus.grade_consist_rows(plus.load())
    check("٦ صفين", len(rows) == 2, rows)
    check("٦ التقلب الأول", rows[0]["sid"] == "fiqh", rows)
    by = {r["sid"]: r for r in rows}
    check("٦ تقلب النحو", by["nahw"]["spread"] == 0.0, by["nahw"])
    check("٦ تقلب الفقه", abs(by["fiqh"]["spread"] - 25.0) < 0.01, by["fiqh"])
    check("٦ متوسط الفقه", abs(by["fiqh"]["avg"] - 75.0) < 0.01, by["fiqh"])
    txt = plus.grade_consist_text(plus.load())
    check("٦ بتتقلب", "بتتقلب" in txt, txt)
    check("٦ ثابتة", "ثابتة" in txt, txt)
    check("٦ الأكتر", "أكتر مادة بتتقلب" in txt, txt)

    # ---------- ٧) الهيلب
    blob = repr(getattr(plus, "HELP_GROUPS", ""))
    check("٧ هيلب exampace", "/exampace" in blob, "")
    check("٧ هيلب gradeconsist", "/gradeconsist" in blob, "")

    print()
    if FAILS:
        print("فشل %d" % len(FAILS))
        return 1
    print("كله تمام ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
