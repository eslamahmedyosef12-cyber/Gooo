#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /moodsubj (طاقتك في كل مادة) + /targetfit (هل هدفك واقعي؟)."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-msub-")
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
    t = plus.now_local().date()

    # ---------- ١) مفيش بيانات
    txt = plus.mood_subj_text(plus.load())
    check("نص فاضي للطاقة", "/mood 4" in txt, txt[:250])
    txt2 = plus.target_fit_text(plus.load())
    check("نص فاضي للأهداف", "/target fiqh 90" in txt2, txt2[:250])

    # ---------- ٢) طاقة لكل مادة
    d1 = (t - dt.timedelta(days=1)).isoformat()
    d2 = (t - dt.timedelta(days=2)).isoformat()
    st = plus.load()
    st["mood"] = {d1: 5, d2: 1}
    st["subj_day"] = {"fiqh::%s" % d1: 40, "alg::%s" % d2: 60}
    plus.save(st)

    rows = plus.mood_subj_rows(plus.load())
    check("مادتين", len(rows) == 2, rows)
    check("الجبر الأول (طاقة ١)", rows[0]["sid"] == "alg", rows[0])
    check("طاقة الفقه ٥", [r for r in rows if r["sid"] == "fiqh"][0]["mood"] == 5.0, rows)

    txt = plus.mood_subj_text(plus.load())
    check("النص فيه تحذير", "وأنت تعبان" in txt, txt[:500])

    # ---------- ٣) أهداف واقعية/غير واقعية
    st = plus.load()
    st["targets"] = {"fiqh": 90, "alg": 60}
    st["grades"] = {
        "fiqh": [{"s": 15, "m": 20, "w": 0, "t": "ج", "d": d1}],
        "alg": [{"s": 18, "m": 20, "w": 0, "t": "أ", "d": d2}],
    }
    plus.save(st)

    rows = plus.target_fit_rows(plus.load())
    check("هدفين", len(rows) == 2, rows)
    fiqh = [r for r in rows if r["sid"] == "fiqh"][0]
    check("الفقه هدف ٩٠ ومتوسط ٧٥", fiqh["target"] == 90.0 and fiqh["avg"] == 75.0, fiqh)
    check("الفقه الأول (أبعد عن الهدف)", rows[0]["sid"] == "fiqh", rows[0])
    alg = [r for r in rows if r["sid"] == "alg"][0]
    check("الجبر هدف ٦٠ ومتوسط ٩٠", alg["target"] == 60.0 and alg["avg"] == 90.0, alg)

    txt = plus.target_fit_text(plus.load())
    check("النص فيه تحذير", "أعلى من متوسطك" in txt, txt[:600])
    check("النص فيه أفضل درجة", "أفضل" in txt, txt[:500])

    # ---------- ٤) مادة بهدف بدون درجات
    st = plus.load()
    st["targets"] = {"fiqh": 85}
    st["grades"] = {}
    plus.save(st)
    txt = plus.target_fit_text(plus.load())
    check("النص فيه مفيش درجات", "مفيش درجات" in txt, txt[:400])

    # ---------- ٥) الأوامر شغالة
    res = plus.handle_command("/moodsubj")
    check("أمر الطاقة شغال", bool(res and res[0]), res)
    res2 = plus.handle_command("/targetfit")
    check("أمر الأهداف شغال", bool(res2 and res2[0]), res2)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات الطاقة في المواد وواقعية الأهداف ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
