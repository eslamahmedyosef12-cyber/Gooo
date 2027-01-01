#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /studyload (عبء المذاكرة) + /nextaction (أهم خطوة) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-sld-")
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

    # ---------- ١) مفيش امتحانات
    check("١ مفيش صفوف", plus.study_load_rows(plus.load()) == [], plus.study_load_rows(plus.load()))
    txt = plus.study_load_text(plus.load())
    check("١ نص", "مفيش امتحانات" in txt, txt)

    # ---------- ٢) امتحان قريب بملفات فاضلة
    plus.set_exam("fiqh", (t + dt.timedelta(days=3)).isoformat())
    rows = plus.study_load_rows(plus.load())
    check("٢ صف واحد", len(rows) == 1, rows)
    r = rows[0] if rows else {}
    check("٢ الأيام", r.get("days") == 3, r)
    check("٢ الفاضل", r.get("left") == 3, r)
    check("٢ في اليوم", r.get("per_day") == 1, r)
    check("٢ الأول", r.get("first") == "الوضوء", r)
    txt = plus.study_load_text(plus.load())
    check("٢ نص العبء", "فاضل <b>3</b>" in txt, txt)
    check("٢ نص اليوم", "ملف/يوم" in txt, txt)

    # ---------- ٣) خلّص ملف → الفاضل بيقل
    st = plus.load()
    st.setdefault("items", {}).setdefault(plus.key("fiqh", "الوضوء"), {})["done"] = True
    plus.save(st)
    rows = plus.study_load_rows(plus.load())
    r = rows[0] if rows else {}
    check("٣ الفاضل قل", r.get("left") == 2, r)
    check("٣ الأول اتغير", r.get("first") == "الصلاة", r)

    # ---------- ٤) مادة خلصت
    st = plus.load()
    for title in ("الوضوء", "الصلاة", "الزكاة"):
        st.setdefault("items", {}).setdefault(plus.key("fiqh", title), {})["done"] = True
    plus.save(st)
    txt = plus.study_load_text(plus.load())
    check("٤ نص خلصت", "خلصت المادة" in txt, txt)

    # ---------- ٥) عبء تقيل
    st = plus.load()
    for title in ("الوضوء", "الصلاة", "الزكاة"):
        st.setdefault("items", {}).setdefault(plus.key("fiqh", title), {})["done"] = False
    plus.save(st)
    plus.set_exam("fiqh", (t + dt.timedelta(days=1)).isoformat())
    plus.set_exam("nahw", (t + dt.timedelta(days=1)).isoformat())
    rows = plus.study_load_rows(plus.load())
    check("٥ صفين", len(rows) == 2, rows)
    check("٥ الأقرب الأول", rows and rows[0]["k"] in ("fiqh", "nahw"), rows)
    txt = plus.study_load_text(plus.load())
    check("٥ نص تقيل", "عبئها تقيل" in txt, txt)

    # ---------- ٦) أهم خطوة: امتحان قريب
    a = plus.next_action(plus.load())
    check("٦ نوع امتحان", a["kind"] == "exam", a)
    check("٦ نص امتحان", "فاضل 1 يوم" in a["text"], a)
    txt = plus.next_action_text(plus.load())
    check("٦ نص الخطوة", "أهم خطوة" in txt and "<code>" in txt, txt)

    # ---------- ٧) من غير امتحان قريب: تحت الهدف
    plus.set_exam("nahw", (t + dt.timedelta(days=30)).isoformat())
    plus.set_exam("fiqh", (t + dt.timedelta(days=30)).isoformat())
    plus.set_target("fiqh", 95, plus.load())
    plus.add_grade("fiqh", "10/20", "اختبار", plus.load())
    a = plus.next_action(plus.load())
    check("٧ نوع الهدف", a["kind"] == "target", a)
    check("٧ أمر الهدف", a["cmd"] == "/gaptarget", a)

    # ---------- ٨) من غير هدف: فايت من الخطة
    st = plus.load()
    st["targets"] = {}
    st.setdefault("plan_assigned", {})["fiqh::الصلاة"] = (t - dt.timedelta(days=2)).isoformat()
    plus.save(st)
    a = plus.next_action(plus.load())
    check("٨ نوع الخطة", a["kind"] == "plan", a)
    check("٨ أمر الخطة", a["cmd"] == "/planmiss", a)

    # ---------- ٩) كله تمام → خطوة حرة
    st = plus.load()
    st["plan_assigned"] = {}
    plus.save(st)
    a = plus.next_action(plus.load())
    check("٩ نوع حر", a["kind"] in ("free", "plan"), a)

    # ---------- ١٠) الأوامر متسجلة
    for cmd in ("/studyload", "/nextaction"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, res is not None and isinstance(res[0], str) and res[0], res)
    res = plus.handle_command("/help")
    h = res[0] if res else ""
    for cmd in ("/studyload", "/nextaction"):
        check("الدليل فيه %s" % cmd, cmd in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
