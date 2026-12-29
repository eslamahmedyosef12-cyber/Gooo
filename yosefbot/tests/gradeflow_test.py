#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /gradeflow + /targetmove في البوت الخاص."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-gf-")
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

    # ---------- 1) إيقاع الدرجات
    txt = plus.grade_flow_text(plus.load())
    check("من غير درجات بيقول", "مفيش درجات" in txt, txt[:160])

    t = plus.now_local().date()
    st = plus.load()
    st["grades"] = {
        "fiqh": [
            {"s": 12, "m": 20, "w": 0, "t": "قديم١", "d": (t - dt.timedelta(days=31)).isoformat()},
            {"s": 13, "m": 20, "w": 0, "t": "قديم٢", "d": (t - dt.timedelta(days=28)).isoformat()},
            {"s": 14, "m": 20, "w": 0, "t": "قديم٣", "d": (t - dt.timedelta(days=25)).isoformat()},
            {"s": 18, "m": 20, "w": 0, "t": "قديم", "d": (t - dt.timedelta(days=20)).isoformat()},
            {"s": 16, "m": 20, "w": 0, "t": "الأسبوع اللي فات", "d": (t - dt.timedelta(days=9)).isoformat()},
            {"s": 19, "m": 20, "w": 0, "t": "النهاردة", "d": t.isoformat()},
        ],
        "alg": [
            {"s": 10, "m": 20, "w": 0, "t": "النهاردة", "d": t.isoformat()},
        ],
    }
    plus.save(st)

    rows = plus.grade_flow(plus.load())
    check("٤ أسابيع", len(rows) == 4, len(rows))
    check("الأسبوع الحالي فيه ٢", rows[0]["n"] == 2, rows[0])
    check("الأسبوع اللي فات فيه ١", rows[1]["n"] == 1, rows[1])
    txt = plus.grade_flow_text(plus.load())
    check("النص فيه متوسط", "متوسط" in txt, txt[:400])
    check("النص فيه ٢ درجة", "2</b> درجة" in txt, txt[:400])

    # ---------- 2) الحركة ناحية الهدف
    txt = plus.target_move_text(plus.load())
    check("من غير أهداف بيقول", "مفيش أهداف" in txt, txt[:160])

    st = plus.load()
    st["targets"] = {"fiqh": 90, "alg": 80}
    plus.save(st)

    rows = plus.target_move_rows(plus.load())
    check("مادتين", len(rows) == 2, rows)
    f = [r for r in rows if r["sid"] == "fiqh"][0]
    check("الفقه ناقص عن هدفه", f["gap"] < 0, f)
    check("الفقه فيه حركة", f["move"] is not None, f)
    a = [r for r in rows if r["sid"] == "alg"][0]
    check("الجبر ناقص 30", int(round(-a["gap"])) == 30, a)
    txt = plus.target_move_text(plus.load())
    check("النص فيه ناقص", "ناقص" in txt, txt[:300])
    check("النص فيه أقرب مادة", "أقرب مادة" in txt, txt[:400])

    # فوق الهدف
    st = plus.load()
    st["targets"]["fiqh"] = 50
    plus.save(st)
    txt = plus.target_move_text(plus.load())
    check("فوق هدفه", "فوق هدفك" in txt, txt[:300])

    res = plus.handle_command("/gradeflow")
    check("أمر الإيقاع شغال", bool(res and res[0]), res)
    res2 = plus.handle_command("/targetmove")
    check("أمر الحركة شغال", bool(res2 and res2[0]), res2)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات إيقاع الدرجات والحركة ناحية الهدف ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
