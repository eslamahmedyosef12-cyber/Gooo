#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار الالتزام بالخطة وتقدير إتمام مادة (البوت الخاص).

    python yosefbot/tests/adherence_subeta_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-adh-")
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


def reset():
    st = plus.load()
    st["items"] = {}
    st["plan_assigned"] = {}
    st["exams"] = {}
    plus.save(st)
    return plus.load()


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس %d" % i} for i in range(1, 9)]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس %d" % i} for i in range(1, 5)]},
    ])
    today = dt.date.today()

    # ---------- مفيش بيانات
    reset()
    text = plus.adherence_text()
    check("الالتزام من غير بيانات", "مفيش ملفات" in text, text[:100])
    stats = plus.adherence_stats()
    check("الإحصائيات أصفار", stats["total"] == 0 and stats["pct"] == 0, stats)

    # ---------- ٣ في وقتهم و٢ متأخرين
    reset()
    st = plus.load()
    d3 = (today - dt.timedelta(days=3)).isoformat()
    d2 = (today - dt.timedelta(days=2)).isoformat()
    for i in range(1, 4):
        k = plus.key("fiqh", "درس %d" % i)
        st["plan_assigned"][k] = d3
        st["items"][k] = {"done": d3, "reviews": 0, "next": "", "saved": False}
    for i in (4, 5):
        k = plus.key("fiqh", "درس %d" % i)
        st["plan_assigned"][k] = d3
        st["items"][k] = {"done": today.isoformat(), "reviews": 0, "next": "", "saved": False}
    plus.save(st)

    stats = plus.adherence_stats()
    check("في وقتهم ٣", stats["on_time"] == 3, stats)
    check("متأخرين ٢", stats["late"] == 2, stats)
    check("النسبة ٦٠٪", stats["pct"] == 60, stats["pct"])
    check("متوسط التأخير ٣", abs(stats["avg_delay"] - 3.0) < 0.01, stats["avg_delay"])
    text = plus.adherence_text()
    check("النص فيه النسبة", "60%" in text, text[:200])
    check("النص فيه المتأخر", "متوسط التأخير" in text, text[:300])
    check("النص فيه أسوأ حاجة", "أكتر حاجات اتأخرت" in text, text[:400])

    # ---------- التزام عالي
    reset()
    st = plus.load()
    for i in range(1, 6):
        k = plus.key("fiqh", "درس %d" % i)
        st["plan_assigned"][k] = d2
        st["items"][k] = {"done": d2, "reviews": 0, "next": "", "saved": False}
    plus.save(st)
    text = plus.adherence_text()
    check("التزام عالي", "التزام عالي" in text, text[:200])
    check("١٠٠٪", "100%" in text, text[:200])

    # ---------- تقدير مادة من غير امتحان
    reset()
    text = plus.subject_eta_text("fiqh")
    check("تقدير مادة فيه العنوان", "متوقع تخلص" in text, text[:100])
    check("تقدير مادة بيقول فاضل", "فاضل" in text, text[:200])

    # ---------- مادة خلصت
    reset()
    for i in range(1, 5):
        plus.mark("alg", "درس %d" % i)
    text = plus.subject_eta_text("alg")
    check("المادة خلصت", "خلصت" in text, text[:200])

    # ---------- معدل بطيء + امتحان قريب
    reset()
    st = plus.load()
    k = plus.key("fiqh", "درس 1")
    st["items"][k] = {"done": (today - dt.timedelta(days=1)).isoformat(),
                      "reviews": 0, "next": "", "saved": False}
    plus.save(st)
    plus.set_exam("fiqh", (today + dt.timedelta(days=2)).isoformat())
    text = plus.subject_eta_text("fiqh")
    check("بيحذر من التأخير", "هتتأخر" in text or "محتاج" in text, text[:400])

    # ---------- مادة مش موجودة
    text = plus.subject_eta_text("bad")
    check("مادة غلط بتترفض", "مش موجودة" in text, text[:80])

    # ---------- الأوامر
    out = plus.handle_command("/adherence", sections=plus.SECTIONS)
    check("أمر /adherence شغال", out and "التزامك بالخطة" in out[0], out and out[0][:80])
    out = plus.handle_command("/eta fiqh", sections=plus.SECTIONS)
    check("أمر /eta بمادة", out and "متوقع تخلص الفقه" in out[0], out and out[0][:100])
    out = plus.handle_command("/eta", sections=plus.SECTIONS)
    check("أمر /eta العام لسه شغال", out and "متوقع أخلص" in out[0], out and out[0][:100])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        for f in FAILS:
            print(" -", f)
        return 1
    print("كل اختبارات الالتزام وتقدير المادة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
