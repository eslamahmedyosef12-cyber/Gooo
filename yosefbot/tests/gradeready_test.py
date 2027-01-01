#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /gradeready (حداثة الدرجات) + /intentdone (تحقيق نية الأسبوع) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-gr-")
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

    # ---------- ١) مفيش امتحانات
    check("١ فاضي", plus.grade_ready_rows(plus.load()) == [], plus.grade_ready_rows(plus.load()))
    check("١ نص", "مفيش امتحانات جاية" in plus.grade_ready_text(plus.load()),
          plus.grade_ready_text(plus.load()))

    # ---------- ٢) امتحان من غير درجات
    plus.set_exam("fiqh", (t + dt.timedelta(days=3)).isoformat())
    rows = plus.grade_ready_rows(plus.load())
    r = rows[0] if rows else {}
    check("٢ صف واحد", len(rows) == 1, rows)
    check("٢ مفيش درجة", r.get("last") == "" and r.get("fresh") is False, r)
    txt = plus.grade_ready_text(plus.load())
    check("٢ نص تحذير", "مفيش درجات خالص" in txt, txt)

    # ---------- ٣) درجة حديثة
    plus.add_grade("fiqh", "17/20", "اختبار", plus.load())
    rows = plus.grade_ready_rows(plus.load())
    r = rows[0] if rows else {}
    check("٣ حديثة", r.get("fresh") is True, r)
    check("٣ النسبة", r.get("pct") == 85, r)
    check("٣ العمر", r.get("age") == 0, r)
    check("٣ نص حديث", "✅" in plus.grade_ready_text(plus.load()), plus.grade_ready_text(plus.load()))

    # ---------- ٤) درجة قديمة
    st = plus.load()
    st["grades"]["fiqh"][-1]["d"] = (t - dt.timedelta(days=30)).isoformat()
    plus.save(st)
    rows = plus.grade_ready_rows(plus.load())
    r = rows[0] if rows else {}
    check("٤ قديمة", r.get("fresh") is False and r.get("age") == 30, r)
    txt = plus.grade_ready_text(plus.load())
    check("٤ نص قديمة", "(قديمة)" in txt, txt)
    check("٤ نص سجّل", "/grade" in txt, txt)

    # ---------- ٥) نية الأسبوع: مفيش نية
    ok, msg = plus.mark_intent_done(plus.load())
    check("٥ رفض", ok is False and "/weekintent" in msg, msg)
    check("٥ نص", "مفيش نية متحددة" in plus.intent_status_text(plus.load()),
          plus.intent_status_text(plus.load()))

    # ---------- ٦) تعليم النية
    plus.set_week_intent("أخلص الفقه", plus.load())
    check("٦ مش محققة", plus.intent_done(plus.load()) is False, plus.intent_done(plus.load()))
    ok, msg = plus.mark_intent_done(plus.load())
    check("٦ اتحققت", ok is True, msg)
    check("٦ الحالة", plus.intent_done(plus.load()) is True, plus.intent_done(plus.load()))
    check("٦ النص", "اتحقت" in plus.intent_status_text(plus.load()), plus.intent_status_text(plus.load()))
    check("٦ في المدرب", "✅" in plus.coach_text(plus.load()), plus.coach_text(plus.load()))

    # ---------- ٧) الأوامر متسجلة
    for cmd in ("/gradeready", "/intentdone"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, res is not None and isinstance(res[0], str) and res[0], res)
    res = plus.handle_command("/help")
    h = res[0] if res else ""
    for cmd in ("/gradeready", "/intentdone"):
        check("الدليل فيه %s" % cmd, cmd in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
