#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /slump (مستوى النشاط) + /comeback (خطة الرجوع) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-slc-")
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
    ])
    t = plus.now_local().date()

    # ---------- ١) مفيش نشاط
    txt = plus.slump_text(plus.load())
    check("النص فيه مستوى نشاطك", "مستوى نشاطك" in txt, txt[:200])
    check("مفيش نشاط الأيام اللي فاتت", "مفيش نشاط مسجل" in txt, txt[:400])
    d = plus.slump_rows(plus.load())
    check("أيام النشاط صفر", d["active_recent"] == 0, d)
    check("empty_recent", d["empty_recent"] is True, d)

    # ---------- ٢) نشاط الأسبوع ده أكتر من اللي قبله
    st = plus.load()
    st["items"] = {"fiqh::الوضوء": {"done": t.isoformat()},
                   "fiqh::الصلاة": {"done": (t - dt.timedelta(days=1)).isoformat()}}
    st["minutes_by_day"] = {t.isoformat(): 60, (t - dt.timedelta(days=1)).isoformat(): 45}
    plus.save(st)
    d = plus.slump_rows(plus.load())
    check("٢ ملفات في الفترة", d["recent"][0] == 2, d["recent"])
    check("١٠٥ دقيقة", d["recent"][1] == 105, d["recent"])
    check("يومين نشاط", d["active_recent"] == 2, d)
    txt = plus.slump_text(plus.load())
    check("بيقول أحسن", "أحسن من الفترة" in txt, txt[:600])

    # ---------- ٣) الفتور: النشاط القديم أكتر
    st = plus.load()
    st["items"] = {}
    st["minutes_by_day"] = {}
    old_items = {}
    old_minutes = {}
    for i in range(8, 14):
        day = (t - dt.timedelta(days=i)).isoformat()
        old_minutes[day] = 120
    for k, i in (("fiqh::الوضوء", 8), ("fiqh::الصلاة", 9)):
        old_items[k] = {"done": (t - dt.timedelta(days=i)).isoformat()}
    st["items"] = old_items
    st["minutes_by_day"] = old_minutes
    plus.save(st)
    d = plus.slump_rows(plus.load())
    check("الفترة الحديثة فاضية", d["recent"] == [0, 0, 0], d["recent"])
    check("الفترة القديمة فيها شغل", d["before"][0] == 2, d["before"])
    txt = plus.slump_text(plus.load())
    check("بيقول مفيش نشاط", "مفيش نشاط مسجل" in txt, txt[:600])

    # ---------- ٤) نشاط قليل بس مش صفر
    st = plus.load()
    st["items"] = {"fiqh::الوضوء": {"done": t.isoformat()}}
    st["minutes_by_day"] = {(t - dt.timedelta(days=10)).isoformat(): 180,
                            (t - dt.timedelta(days=11)).isoformat(): 180}
    plus.save(st)
    txt = plus.slump_text(plus.load())
    check("تحذير النزول", "نزل أكتر من النص" in txt or "أقل شوية" in txt, txt[:700])

    # ---------- ٥) الرجوع
    st = plus.load()
    st["last_active"] = t.isoformat()
    plus.save(st)
    txt = plus.comeback_text(plus.load())
    check("ماشي أصلًا", "انت ماشي أصلًا" in txt, txt[:300])

    st = plus.load()
    st["last_active"] = (t - dt.timedelta(days=5)).isoformat()
    plus.save(st)
    txt = plus.comeback_text(plus.load())
    check("النص فيه الأيام", "فاضل 5 يوم" in txt, txt[:300])
    check("فيه ٣ خطوات", "1)" in txt and "3)" in txt, txt[:600])
    check("فيه startnow", "startnow" in txt, txt[:600])

    st = plus.load()
    st["last_active"] = ""
    plus.save(st)
    txt = plus.comeback_text(plus.load())
    check("من غير نشاط", "مفيش نشاط مسجل" in txt, txt[:300])

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
