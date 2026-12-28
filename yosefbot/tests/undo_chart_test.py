#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /undo (تراجع) و /chart (مخطط الأسبوع) في البوت الخاص."""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-uc-")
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

    t = plus.week_chart_text()
    check("مخطط فاضي", "مفيش جلسات تركيز" in t, t[:200])

    st = plus.load()
    today_s = plus.today()
    st["sessions_log"] = [
        {"ts": today_s + "T10:00:00", "min": 50, "sid": "fiqh"},
        {"ts": today_s + "T18:00:00", "min": 10, "sid": "fiqh"},
    ]
    plus.save(st)
    t = plus.week_chart_text()
    check("فيه إجمالي", "الإجمالي: <b>60</b>" in t, t[:400])
    check("فيه بار", "█" in t, t[:400])
    check("فيه متوسط", "المتوسط اليومي" in t, t[:400])

    u = plus.undo_last()
    check("مفيش تراجع", "مفيش حاجة أتراجع عنها" in u, u[:200])

    res = plus.handle_command("/gradesclear fiqh")
    check("أمر خطير اشتغل", res is not None, res)
    st = plus.load()
    check("فيه نسخة", isinstance(st.get("_snap"), dict), list(st.keys())[:5])

    plus.add_grade("fiqh", "15/20", "امتحان")
    st = plus.load()
    before = len((st.get("grades") or {}).get("fiqh") or [])
    check("الدرجة اتسجلت", before >= 1, before)

    res = plus.handle_command("/undo")
    check("التراجع رجّع", res and "رجّعت بياناتك" in res[0], (res or [""])[0][:200])
    st = plus.load()
    after = len((st.get("grades") or {}).get("fiqh") or [])
    check("الدرجة اللي بعد النسخة اتشالت", after < before, (before, after))
    check("النسخة اتشالت", not st.get("_snap"), st.get("_snap"))

    u = plus.undo_last()
    check("مفيش تراجع تاني", "مفيش حاجة أتراجع عنها" in u, u[:150])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات التراجع والمخطط ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
