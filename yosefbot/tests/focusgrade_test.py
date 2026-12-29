#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /focusgrade + /gradesplit في البوت الخاص."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-fg-")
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
        {"k": "eng", "n": "الإنجليزي", "items": [{"t": "Unit 1"}]},
    ])

    # ---------- 1) تركيز مقابل درجات
    txt = plus.focus_grade_text(plus.load())
    check("من غير بيانات بيقول", "/focus 25" in txt, txt[:200])

    t = plus.now_local().date()
    st = plus.load()
    st["sessions_log"] = [
        {"ts": t.isoformat(), "min": 90},
        {"ts": (t - dt.timedelta(days=1)).isoformat(), "min": 30},
        {"ts": (t - dt.timedelta(days=9)).isoformat(), "min": 10},
    ]
    st["grades"] = {
        "fiqh": [{"s": 19, "m": 20, "w": 0, "t": "اختبار", "d": t.isoformat()}],
        "alg": [{"s": 10, "m": 20, "w": 0, "t": "اختبار",
                 "d": (t - dt.timedelta(days=9)).isoformat()}],
    }
    plus.save(st)

    rows = plus.focus_grade_rows(plus.load())
    check("٤ أسابيع", len(rows) == 4, len(rows))
    check("الأسبوع ده 120 دقيقة", rows[0]["min"] == 120, rows[0])
    check("الأسبوع ده متوسط 95", int(round(rows[0]["avg"])) == 95, rows[0])
    check("الأسبوع اللي فات 10 دقايق", rows[1]["min"] == 10, rows[1])
    txt = plus.focus_grade_text(plus.load())
    check("النص فيه دقيقة", "دقيقة" in txt, txt[:400])
    check("النص فيه فرق الدرجات", "نقطة" in txt, txt[:600])

    # ---------- 2) توزيع الدرجات
    txt = plus.grade_split_text(plus.load())
    check("النص فيه الفقه", "الفقه" in txt, txt[:300])
    check("النص فيه مهمل", "مفيش ولا درجة" in txt, txt[:400])
    check("النص فيه الإنجليزي", "الإنجليزي" in txt, txt[:400])

    rows = plus.grade_split_rows(plus.load())
    check("٣ مواد", len(rows) == 3, rows)
    check("اللي فيه درجات الأول", rows[0]["n"] == 1 and rows[1]["n"] == 1, rows)
    check("الفاضي آخر واحد", rows[-1]["sid"] == "eng", rows)
    check("الإنجليزي صفر", [r for r in rows if r["sid"] == "eng"][0]["n"] == 0, rows)

    res = plus.handle_command("/focusgrade")
    check("أمر التركيز شغال", bool(res and res[0]), res)
    res2 = plus.handle_command("/gradesplit")
    check("أمر التوزيع شغال", bool(res2 and res2[0]), res2)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات التركيز مقابل الدرجات وتوزيع الدرجات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
