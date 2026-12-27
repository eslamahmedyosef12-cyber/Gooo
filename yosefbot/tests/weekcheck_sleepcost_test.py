#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: شيك ليست الأسبوع /weekcheck + تكلفة السهر /sleepcost (البوت الخاص).

    python yosefbot/tests/weekcheck_sleepcost_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-wc-")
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


def day(offset):
    return (dt.date.fromisoformat(plus.today()) - dt.timedelta(days=offset)).isoformat()


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}, {"t": "الصلاة"}, {"t": "الزكاة"}]},
    ])

    # ---------- شيك ليست فاضي
    st = plus.load()
    rows = plus.week_check_rows(st)
    check("٥ بنود", len(rows) == 5, rows)
    check("كلهم ناقصين", not any(r["ok"] for r in rows), rows)
    txt = plus.week_check_text(st)
    check("عنوان الشيك", "شيك ليست آخر 7 يوم" in txt, txt[:200])
    check("فيه العدد", "خلّصت <b>0</b> من <b>5</b>" in txt, txt[:400])
    check("فيه الناقص", "الناقص" in txt, txt[:600])

    # ---------- نكمل البنود
    st = plus.load()
    st["items"] = {
        "fiqh::الوضوء": {"done": day(1)},
        "fiqh::الصلاة": {"done": day(2)},
        "fiqh::الزكاة": {"done": day(3)},
    }
    st["minutes_by_day"] = {day(1): 60, day(2): 40}
    st["notes"] = {"fiqh::الوضوء": "ملاحظة"}
    st["notes_reviewed"] = {"fiqh::الوضوء": day(1), "fiqh::الصلاة": day(2), "fiqh::الزكاة": day(3)}
    st["mistake_bank"] = [{"d": day(2), "sid": "fiqh", "what": "غلطة", "why": "", "fixed": day(1)}]
    plus.save(st)

    rows = plus.week_check_rows()
    check("كلهم كاملين", all(r["ok"] for r in rows), rows)
    txt = plus.week_check_text()
    check("فيه الاحتفال", "كل حاجة اتعملت" in txt, txt[:400])
    check("فيه 5 من 5", "5</b> من <b>5" in txt, txt[:400])

    # ---------- تكلفة السهر
    st = plus.load()
    st["sleep"] = {day(4): 8.0, day(3): 8.0, day(2): 5.0, day(1): 5.0}
    st["minutes_by_day"] = {day(3): 60, day(2): 70, day(1): 20, day(0): 30}
    st["items"] = {
        "fiqh::الوضوء": {"done": day(3)},
        "fiqh::الصلاة": {"done": day(3)},
    }
    plus.save(st)

    d = plus.sleep_cost_stats(None, 14)
    check("فيه إحصاء", d is not None, d)
    check("متوسط الكويس", int(round(d["good_min"])) == 65, d)
    check("متوسط القصير", int(round(d["short_min"])) == 25, d)

    txt = plus.sleep_cost_text(None, 14)
    check("عنوان التكلفة", "تكلفة السهر" in txt, txt[:200])
    check("فيه الفرق", "40" in txt, txt[:400])
    check("فيه النتيجة", "بتكلفك" in txt, txt[:400])

    # بيانات مش كفاية
    st = plus.load()
    st["sleep"] = {day(1): 8.0}
    plus.save(st)
    check("بيانات قليلة", plus.sleep_cost_stats(None, 14) is None, plus.sleep_cost_stats(None, 14))
    check("نص البيانات القليلة", "محتاج تسجل نومك" in plus.sleep_cost_text(None, 14),
          plus.sleep_cost_text(None, 14)[:200])

    # ---------- من الأوامر
    out = plus.handle_command("/weekcheck")
    check("أمر weekcheck", out and "شيك ليست" in out[0], (out or [None])[0])
    out = plus.handle_command("/شيك_ليست_الأسبوع")
    check("العربي شيك", out and "شيك ليست" in out[0], (out or [None])[0])
    out = plus.handle_command("/sleepcost")
    check("أمر sleepcost", out and "تكلفة السهر" in out[0], (out or [None])[0])
    out = plus.handle_command("/تكلفة_السهر")
    check("العربي تكلفة", out and "تكلفة السهر" in out[0], (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه weekcheck", "/weekcheck" in h, "")
    check("الدليل فيه sleepcost", "/sleepcost" in h, "")
    check("مفيش تكرار", h.count("/weekcheck") == 1 and h.count("/sleepcost") == 1, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الشيك ليست وتكلفة السهر ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
