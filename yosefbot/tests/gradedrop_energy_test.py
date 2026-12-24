#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار نزول الدرجات /gradedrop و طاقتك وإنتاجك /energy (البوت الخاص).

    python yosefbot/tests/gradedrop_energy_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-ge-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس %d" % i} for i in range(1, 4)]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس %d" % i} for i in range(1, 3)]},
        {"k": "eng", "n": "الإنجليزي", "items": [{"t": "درس %d" % i} for i in range(1, 5)]},
    ])
    st = plus.load()
    st["grades"] = {}
    st["mood"] = {}
    st["minutes_by_day"] = {}
    st["items"] = {}
    plus.save(st)

    # ---------- نزول الدرجات
    text = plus.gradedrop_text()
    check("مفيش نزول", "مفيش مادة درجاتها نزلت" in text, text[:200])
    check("بيشرح", "لما تسجل درجات" in text, text)

    plus.add_grade("fiqh", "18/20")
    plus.add_grade("fiqh", "19/20")
    plus.add_grade("fiqh", "11/20")
    drops = plus.grade_drops()
    check("مادة واحدة نزلت", len(drops) == 1, drops)
    check("هي الفقه", drops[0]["sid"] == "fiqh", drops)
    check("النزول ٣٨", int(round(drops[0]["drop"])) == 38, drops[0])
    check("آخر درجة ٥٥", int(round(drops[0]["last"])) == 55, drops[0])

    text = plus.gradedrop_text()
    check("النص فيه الفقه", "الفقه" in text, text)
    check("النص فيه نزلت", "نزلت" in text, text)
    check("النص فيه /miss", "/miss fiqh" in text, text)
    check("النص فيه /target", "/target fiqh" in text, text)

    # مادة بدرجة واحدة بس مش بتتحسب
    plus.add_grade("alg", "10/20")
    check("درجة واحدة مش نزول", len(plus.grade_drops()) == 1, plus.grade_drops())

    # نزول بسيط أقل من ١٠ نقط مش بيتحسب
    plus.add_grade("alg", "18/20")
    plus.add_grade("alg", "16/20")
    check("نزول بسيط مش بيتحسب", len(plus.grade_drops()) == 1, plus.grade_drops())
    check("بحد أقل برضه واحد", len(plus.grade_drops(min_drop=5.0)) == 1,
          plus.grade_drops(min_drop=5.0))

    # ---------- الطاقة والإنتاج
    text = plus.energy_text()
    check("محتاج بيانات", "محتاج تسجل طاقتك" in text, text[:200])
    check("النص فيه الأمر", "/mood" in text, text)

    st = plus.load()
    d = plus.now_local().date()
    st["mood"] = {}
    st["minutes_by_day"] = {}
    st["items"] = {}
    hi_days = [(d - plus.dt.timedelta(days=1)).isoformat(),
               (d - plus.dt.timedelta(days=3)).isoformat(),
               (d - plus.dt.timedelta(days=5)).isoformat()]
    lo_days = [(d - plus.dt.timedelta(days=2)).isoformat(),
               (d - plus.dt.timedelta(days=4)).isoformat()]
    for day in hi_days:
        st["mood"][day] = 5
        st["minutes_by_day"][day] = 120
        idx = hi_days.index(day) + 1
        st["items"][plus.key("fiqh", "درس %d" % idx)] = {"done": day}
        st["items"][plus.key("eng", "درس %d" % idx)] = {"done": day}
    for day in lo_days:
        st["mood"][day] = 1
        st["minutes_by_day"][day] = 20
        idx = lo_days.index(day) + 1
        st["items"][plus.key("alg", "درس %d" % idx)] = {"done": day}
    plus.save(st)

    e = plus.energy_stats()
    check("٣ أيام عالية", e["high_days"] == 3, e)
    check("٢ يوم واطي", e["low_days"] == 2, e)
    check("متوسط ملفات عالي ٢", abs(e["high_files"] - 2.0) < 0.01, e)
    check("متوسط ملفات واطي ١", abs(e["low_files"] - 1.0) < 0.01, e)
    check("دقايق عالية ١٢٠", abs(e["high_min"] - 120.0) < 0.01, e)
    check("دقايق واطية ٢٠", abs(e["low_min"] - 20.0) < 0.01, e)

    text = plus.energy_text()
    check("النص فيه أيام عالية", "أيام طاقة عالية" in text, text)
    check("النص فيه أيام واطية", "أيام طاقة واطية" in text, text)
    check("النص فيه المقارنة", "أكتر" in text, text)
    check("النص فيه النصيحة", "💡" in text, text)

    # ---------- الأوامر
    res = plus.handle_command("/gradedrop")
    check("الأمر /gradedrop شغال", res and res[0] and "نزول درجات" in res[0],
          (res or [None])[0])
    res = plus.handle_command("/energy")
    check("الأمر /energy شغال", res and res[0] and "طاقتك وإنتاجك" in res[0],
          (res or [None])[0])

    hl = plus.help_text()
    for cmd in ("/gradedrop", "/energy"):
        check("الدليل فيه %s" % cmd, cmd in hl, hl[:200])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات نزول الدرجات والطاقة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
