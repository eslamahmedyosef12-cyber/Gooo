#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /planchurn (تغييرات الخطة) + /moodgrade (طاقتك ودرجاتك)."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-churn-")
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
    t = plus.now_local()
    t = t.replace(tzinfo=None)

    # ---------- ١) تغييرات الخطة: فاضي
    txt = plus.plan_churn_text(plus.load())
    check("من غير سجل بيقول", "/planauto" in txt, txt[:200])

    # ---------- ٢) تغييرات كتيرة في آخر أسبوعين
    st = plus.load()
    st["plan_assigned"] = {"fiqh::الوضوء": t.date().isoformat(),
                           "alg::المعادلات": t.date().isoformat()}
    st["plan_log"] = [
        {"ts": (t - dt.timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%S"), "from": 6, "to": 9},
        {"ts": (t - dt.timedelta(days=3)).strftime("%Y-%m-%dT%H:%M:%S"), "from": 9, "to": 7},
        {"ts": (t - dt.timedelta(days=5)).strftime("%Y-%m-%dT%H:%M:%S"), "from": 4, "to": 6},
        {"ts": (t - dt.timedelta(days=8)).strftime("%Y-%m-%dT%H:%M:%S"), "from": 5, "to": 4},
        {"ts": (t - dt.timedelta(days=40)).strftime("%Y-%m-%dT%H:%M:%S"), "from": 3, "to": 5},
    ]
    plus.save(st)

    c = plus.plan_churn(plus.load())
    check("٤ تغييرات في ١٤ يوم", c["changes"] == 4, c)
    check("الخطة فيها ملفين", c["now"] == 2, c)
    check("آخر تغيير امبارح", c["last_days"] == 1, c)
    check("متوسط التغيير ٢", c["avg_shift"] == 2.0, c)
    check("السجل الكلي ٥", c["total"] == 5, c)

    txt = plus.plan_churn_text(plus.load())
    check("النص فيه العدد", "<b>4</b>" in txt, txt[:300])
    check("النص فيه حكم التغيير", "التغيير متوسط" in txt, txt[:500])

    # ---------- ٣) خطة ثابتة
    st = plus.load()
    st["plan_log"] = [{"ts": (t - dt.timedelta(days=20)).strftime("%Y-%m-%dT%H:%M:%S"),
                       "from": 4, "to": 6}]
    plus.save(st)
    txt = plus.plan_churn_text(plus.load())
    check("سجل قديم = مفيش تغييرات", "مفيش تغييرات في الفترة" in txt, txt[:300])

    # ---------- ٤) طاقتك ودرجاتك
    txt = plus.mood_grade_text(plus.load())
    check("من غير بيانات بيقول", "/mood 4" in txt, txt[:200])

    st = plus.load()
    d_hi = (t.date() - dt.timedelta(days=2)).isoformat()
    d_hi2 = (t.date() - dt.timedelta(days=6)).isoformat()
    d_lo = (t.date() - dt.timedelta(days=3)).isoformat()
    st["mood"] = {d_hi: 5, d_hi2: 4, d_lo: 2}
    st["grades"] = {
        "fiqh": [{"s": 19, "m": 20, "w": 0, "t": "أ", "d": d_hi},
                 {"s": 18, "m": 20, "w": 0, "t": "أ", "d": d_hi2},
                 {"s": 12, "m": 20, "w": 0, "t": "ج", "d": d_lo}],
        "alg": [{"s": 20, "m": 20, "w": 0, "t": "أ", "d": d_hi}],
    }
    plus.save(st)

    r = plus.mood_grade_rows(plus.load())
    check("٣ درجات في طاقة عالية", r["high"]["n"] == 3, r)
    check("متوسط العالي ٩٥", r["high"]["avg"] == 95.0, r)
    check("درجة واحدة واطية", r["low"]["n"] == 1, r)
    check("متوسط الواطي ٦٠", r["low"]["avg"] == 60.0, r)
    check("مفيش متوسط", r["mid"]["n"] == 0, r)

    txt = plus.mood_grade_text(plus.load())
    check("النص فيه الفرق", "بتجيب أعلى" in txt, txt[:600])

    # ---------- ٥) الأمر شغال
    res = plus.handle_command("/planchurn")
    check("أمر تغييرات الخطة شغال", bool(res and res[0]), res)
    res2 = plus.handle_command("/moodgrade")
    check("أمر طاقتي ودرجاتي شغال", bool(res2 and res2[0]), res2)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات تغييرات الخطة وطاقتي ودرجاتي ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
