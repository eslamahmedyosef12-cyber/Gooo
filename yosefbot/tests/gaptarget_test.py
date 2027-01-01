#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /gaptarget (الفرق عن الهدف) + /planmiss (اللي فات من الخطة) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-gap-")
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

    # ---------- ١) مفيش أهداف
    txt = plus.target_gap_text(plus.load())
    check("١ مفيش أهداف", "مفيش مادة ليها هدف" in txt, txt)
    check("١ صفوف فاضية", plus.target_gap_rows(plus.load()) == [], plus.target_gap_rows(plus.load()))

    # ---------- ٢) هدف من غير درجات
    st = plus.load()
    plus.set_target("fiqh", 90, st)
    st = plus.load()
    rows = plus.target_gap_rows(st)
    check("٢ صف واحد", len(rows) == 1, rows)
    check("٢ الهدف", rows and rows[0]["target"] == 90.0, rows)
    check("٢ مفيش متوسط", rows and rows[0]["avg"] is None, rows)
    txt = plus.target_gap_text(st)
    check("٢ نص", "مفيش درجات مسجلة" in txt, txt)

    # ---------- ٣) تحت الهدف
    plus.add_grade("fiqh", "14/20", "اختبار", plus.load())
    st = plus.load()
    rows = plus.target_gap_rows(st)
    r = rows[0] if rows else {}
    check("٣ المتوسط", r.get("avg") is not None and abs(r["avg"] - 70.0) < 0.01, r)
    check("٣ الفرق سالب", r.get("gap") is not None and r["gap"] < 0, r)
    txt = plus.target_gap_text(st)
    check("٣ نص ناقص", "ناقصك" in txt, txt)
    check("٣ نص محتاج", "محتاج" in txt, txt)

    # ---------- ٤) فوق الهدف
    plus.add_grade("fiqh", "20/20", "اختبار", plus.load())
    plus.set_target("fiqh", 80, plus.load())
    st = plus.load()
    rows = plus.target_gap_rows(st)
    r = rows[0] if rows else {}
    check("٤ المتوسط أعلى", r.get("avg") is not None and r["avg"] > 80.0, r)
    check("٤ فوق", r.get("gap") is not None and r["gap"] > 0, r)
    txt = plus.target_gap_text(st)
    check("٤ نص فوق", "فوق الهدف" in txt, txt)

    # ---------- ٥) مادتين: الأضعف الأول
    plus.set_target("nahw", 80, plus.load())
    plus.add_grade("nahw", "10/20", "اختبار", plus.load())
    st = plus.load()
    rows = plus.target_gap_rows(st)
    check("٥ صفين", len(rows) == 2, rows)
    check("٥ الأضعف الأول", rows and rows[0]["sid"] == "nahw", rows)

    # ---------- ٦) اللي فات من الخطة
    st = plus.load()
    check("٦ مفيش فايت", plus.plan_missed_rows(st) == [], plus.plan_missed_rows(st))
    check("٦ نص", "مفيش حاجة فاتت" in plus.plan_missed_text(st), plus.plan_missed_text(st))
    t = plus.now_local().date()
    st = plus.load()
    st.setdefault("plan_assigned", {})
    st["plan_assigned"]["fiqh::الوضوء"] = (t - dt.timedelta(days=3)).isoformat()
    st["plan_assigned"]["fiqh::الصلاة"] = (t - dt.timedelta(days=1)).isoformat()
    st["plan_assigned"]["nahw::المرفوعات"] = t.isoformat()
    plus.save(st)
    rows = plus.plan_missed_rows(plus.load())
    check("٦ عنصرين فاتوا", len(rows) == 2, rows)
    check("٦ الأقدم الأول", rows and rows[0]["title"] == "الوضوء", rows)
    txt = plus.plan_missed_text(plus.load())
    check("٦ نص الفقه", "الفقه" in txt, txt)
    check("٦ النهارده مش فايت", "المرفوعات" not in txt, txt)
    check("٦ الإجمالي", "<b>2</b>" in txt, txt)

    # ---------- ٧) الأوامر متسجلة
    for cmd in ("/gaptarget", "/planmiss"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, res is not None and isinstance(res[0], str) and res[0], res)
    help_txt = "".join(x[0] for x in [(" ",)] if False) or ""
    for cmd in ("/gaptarget", "/planmiss"):
        res = plus.handle_command("/help")
        check("الدليل فيه %s" % cmd, cmd in (res[0] if res else ""), (res[0][-200:] if res else ""))

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
