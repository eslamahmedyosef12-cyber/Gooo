#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /focusmix (توزيع جلسات التركيز) + /planrest (أيام خطتك) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-fm-")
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

    # ---------- ١) مفيش جلسات
    b = plus.focus_mix(30, plus.load())
    check("١ صفر", b["n"] == 0, b)
    txt = plus.focus_mix_text(30, plus.load())
    check("١ نص", "مفيش جلسات تركيز" in txt, txt)

    # ---------- ٢) جلسات بأطوال مختلفة
    st = plus.load()
    st["sessions_log"] = [
        {"ts": t.isoformat() + "T10:00:00", "min": 10},
        {"ts": t.isoformat() + "T12:00:00", "min": 25},
        {"ts": (t - dt.timedelta(days=1)).isoformat() + "T09:00:00", "min": 50},
    ]
    plus.save(st)
    b = plus.focus_mix(30, plus.load())
    check("٢ العدد", b["n"] == 3, b)
    check("٢ الإجمالي", b["total"] == 85, b)
    check("٢ المتوسط", b["avg"] == 28, b)
    check("٢ الأطول", b["longest"] == 50, b)
    check("٢ قصيرة", b["buckets"]["short"] == 1, b)
    check("٢ متوسطة", b["buckets"]["mid"] == 1, b)
    check("٢ طويلة", b["buckets"]["long"] == 1, b)
    txt = plus.focus_mix_text(30, plus.load())
    check("٢ نص", "توزيع جلسات تركيزك" in txt, txt)
    check("٢ نص متوسط", "متوسط الجلسة: <b>28</b>" in txt, txt)

    # ---------- ٣) جلسات قصيرة كتير
    st = plus.load()
    st["sessions_log"] = [{"ts": t.isoformat() + "T10:00:00", "min": 5} for _ in range(5)]
    plus.save(st)
    txt = plus.focus_mix_text(30, plus.load())
    check("٣ نص قصيرة", "معظم جلساتك قصيرة" in txt, txt)

    # ---------- ٤) جلسات طويلة كتير
    st = plus.load()
    st["sessions_log"] = [{"ts": t.isoformat() + "T10:00:00", "min": 60} for _ in range(3)]
    plus.save(st)
    txt = plus.focus_mix_text(30, plus.load())
    check("٤ نص طويلة", "جلساتك طويلة" in txt, txt)

    # ---------- ٥) بره النافذة
    st = plus.load()
    st["sessions_log"] = [{"ts": (t - dt.timedelta(days=200)).isoformat() + "T10:00:00", "min": 30}]
    plus.save(st)
    check("٥ بره النافذة", plus.focus_mix(30, plus.load())["n"] == 0,
          plus.focus_mix(30, plus.load()))

    # ---------- ٦) أيام الخطة: فاضية
    st = plus.load()
    st["sessions_log"] = []
    st["plan_assigned"] = {}
    plus.save(st)
    rows = plus.plan_rest_rows(plus.load(), 7)
    check("٦ سبعة أيام", len(rows) == 7, rows)
    check("٦ كله فاضي", all(r["n"] == 0 for r in rows), rows)
    txt = plus.plan_rest_text(plus.load(), 7)
    check("٦ نص", "مفيش ملفات في الخطة" in txt, txt)

    # ---------- ٧) أيام فيها شغل
    st = plus.load()
    st["plan_assigned"] = {
        plus.key("fiqh", "الوضوء"): t.isoformat(),
        plus.key("fiqh", "الصلاة"): t.isoformat(),
        plus.key("nahw", "المرفوعات"): (t + dt.timedelta(days=2)).isoformat(),
    }
    plus.save(st)
    rows = plus.plan_rest_rows(plus.load(), 7)
    check("٧ النهارده", rows[0]["n"] == 2, rows)
    check("٧ بعد يومين", rows[2]["n"] == 1, rows)
    check("٧ العدد الكلي", sum(r["n"] for r in rows) == 3, rows)
    check("٧ الاسم", rows[0]["name"] in plus.WEEKDAYS_AR, rows)
    txt = plus.plan_rest_text(plus.load(), 7)
    check("٧ نص محمّل", "أكتر يوم محمّل" in txt, txt)
    check("٧ نص فاضي", "أيام فاضية" in txt, txt)

    # ---------- ٨) ملف خلص مش محسوب
    st = plus.load()
    st["items"] = {plus.key("fiqh", "الوضوء"): {"done": t.isoformat()}}
    plus.save(st)
    rows = plus.plan_rest_rows(plus.load(), 7)
    check("٨ الخلصان مش محسوب", rows[0]["n"] == 1, rows)

    # ---------- ٩) الأوامر شغالة
    for cmd in ("/focusmix", "/planrest"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, res is not None and isinstance(res[0], str) and res[0], res)
    res = plus.handle_command("/help")
    h = res[0] if res else ""
    for cmd in ("/focusmix", "/planrest"):
        check("الدليل فيه %s" % cmd, cmd in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
