#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /gradefit (درجاتك مقابل هدفك) + /examgoal (نتايج امتحاناتك) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-gf-")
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
    ])
    t = plus.now_local().date()

    # ---------- ١) مفيش درجات ولا أهداف
    rows = plus.grade_fit_rows(plus.load())
    check("١ فاضي", rows == [], rows)
    txt = plus.grade_fit_text(plus.load())
    check("١ العنوان", "درجاتك مقابل هدفك" in txt, txt[:80])
    check("١ مفيش", "مفيش درجات" in txt, txt)

    # ---------- ٢) درجة بلا هدف
    st = plus.load()
    st.setdefault("grades", {})["fiqh"] = [
        {"s": 18, "m": 20, "w": 1, "t": "شهري", "d": t.isoformat()}]
    plus.save(st)
    rows = plus.grade_fit_rows(plus.load())
    check("٢ صف واحد", len(rows) == 1, rows)
    check("٢ النسبة", abs(rows[0]["pct"] - 90.0) < 0.01, rows)
    check("٢ مفيش هدف", rows[0]["gap"] is None, rows)
    txt = plus.grade_fit_text(plus.load())
    check("٢ مفيش هدف نص", "مفيش هدف" in txt, txt)

    # ---------- ٣) هدف فوق وتحت
    st = plus.load()
    st.setdefault("targets", {})["fiqh"] = 85
    st.setdefault("targets", {})["nahw"] = 80
    st.setdefault("grades", {})["nahw"] = [
        {"s": 14, "m": 20, "w": 1, "t": "شهري", "d": t.isoformat()}]
    plus.save(st)
    rows = plus.grade_fit_rows(plus.load())
    check("٣ صفين", len(rows) == 2, rows)
    check("٣ الترتيب", rows[0]["sid"] == "nahw", rows)
    by = {r["sid"]: r for r in rows}
    check("٣ فجوة النحو", abs(by["nahw"]["gap"] + 10.0) < 0.01, by["nahw"])
    check("٣ فجوة الفقه", abs(by["fiqh"]["gap"] - 5.0) < 0.01, by["fiqh"])
    txt = plus.grade_fit_text(plus.load())
    check("٣ فوق", "فوقه" in txt, txt)
    check("٣ ورا", "وراه" in txt, txt)
    check("٣ العد", "فوق الهدف" in txt and "ورا الهدف" in txt, txt)
    check("٣ أكبر فجوة", "أكبر فجوة" in txt, txt)

    # ---------- ٤) نتايج امتحانات — فاضي
    txt = plus.exam_goal_text(plus.load())
    check("٤ العنوان", "نتايج امتحاناتك" in txt, txt[:80])
    check("٤ مفيش", "مفيش نتايج" in txt, txt)

    # ---------- ٥) نتايج امتحانات بأرقام
    st = plus.load()
    st.setdefault("exam_results", {})["fiqh"] = [
        {"d": (t - dt.timedelta(days=20)).isoformat(), "s": 15, "m": 20},
        {"d": (t - dt.timedelta(days=5)).isoformat(), "s": 19, "m": 20},
    ]
    st.setdefault("exam_results", {})["nahw"] = [
        {"d": (t - dt.timedelta(days=30)).isoformat(), "s": 18, "m": 20},
        {"d": (t - dt.timedelta(days=3)).isoformat(), "s": 12, "m": 20},
    ]
    plus.save(st)
    rows = plus.exam_goal_rows(plus.load())
    check("٥ صفين", len(rows) == 2, rows)
    by = {r["sid"]: r for r in rows}
    check("٥ عدد الفقه", by["fiqh"]["count"] == 2, by["fiqh"])
    check("٥ متوسط الفقه", abs(by["fiqh"]["avg"] - 85.0) < 0.01, by["fiqh"])
    check("٥ أحسن الفقه", abs(by["fiqh"]["best"] - 95.0) < 0.01, by["fiqh"])
    check("٥ آخر الفقه", abs(by["fiqh"]["last"] - 95.0) < 0.01, by["fiqh"])
    check("٥ فجوة الفقه", abs(by["fiqh"]["gap"] - 10.0) < 0.01, by["fiqh"])
    check("٥ فجوة النحو", abs(by["nahw"]["gap"] + 20.0) < 0.01, by["nahw"])
    txt = plus.exam_goal_text(plus.load())
    check("٥ النص", "متوسط" in txt and "أحسن" in txt, txt)
    check("٥ الهبوط", "أقل من متوسطك" in txt, txt)

    # ---------- ٦) الهيلب
    blob = repr(getattr(plus, "HELP_GROUPS", ""))
    check("٦ هيلب gradefit", "/gradefit" in blob, "")
    check("٦ هيلب examgoal", "/examgoal" in blob, "")

    print()
    if FAILS:
        print("فشل %d" % len(FAILS))
        return 1
    print("كله تمام ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
