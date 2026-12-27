#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: كرر آخر جلسة /focuslast + عمر ملفات الخطة /planage (البوت الخاص).

    python yosefbot/tests/focuslast_planage_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-fp-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}, {"t": "الصلاة"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}]},
    ])

    # ---------- فاضي
    st = plus.load()
    check("مفيش جلسة", plus.focus_last_session(st) is None, plus.focus_last_session(st))
    out = plus.handle_command("/focuslast")
    check("أمر من غير جلسات", out and "مفيش جلسة مسجلة" in out[0], (out or [None])[0])
    check("خطة فاضية", "مفيش ملفات قديمة" in plus.plan_age_text(st), plus.plan_age_text(st)[:150])

    # ---------- جلسة أخيرة
    st = plus.load()
    st["sessions_log"] = [
        {"ts": day(2) + "T09:00:00", "min": 15, "item": "الصلاة"},
        {"ts": day(1) + "T20:00:00", "min": 30, "item": "الوضوء"},
    ]
    plus.save(st)

    last = plus.focus_last_session()
    check("آخر جلسة", last and last["title"] == "الوضوء" and last["min"] == 30, last)
    check("المادة", last and last["sid"] == "fiqh", last)

    out = plus.handle_command("/focuslast")
    check("أمر focuslast", out and "زي آخر مرة" in out[0], (out or [None])[0])
    f = plus.focus_state()
    check("اتبدأت جلسة", bool(f) and int(f.get("minutes")) == 30, f)
    check("نفس الملف", f and f.get("title") == "الوضوء", f)
    check("نفس المادة", f and f.get("sid") == "fiqh", f)

    out = plus.handle_command("/كرر_آخر_جلسة")
    check("الاسم العربي", out and "زي آخر مرة" in out[0], (out or [None])[0])

    # ---------- عمر ملفات الخطة
    st = plus.load()
    st["plan_assigned"] = {
        "fiqh::الوضوء": day(10),
        "fiqh::الصلاة": day(3),
        "alg::المعادلات": day(20),
    }
    st["items"] = {"alg::المعادلات": {"done": day(2)}}
    plus.save(st)

    rows = plus.plan_age_rows()
    check("ملفين", len(rows) == 2, rows)
    check("الأقدم الأول", rows[0]["title"] == "الوضوء" and rows[0]["age"] == 10, rows[0])
    check("التاني", rows[1]["title"] == "الصلاة" and rows[1]["age"] == 3, rows[1])
    check("المنتهي مستبعد", all(r["title"] != "المعادلات" for r in rows), rows)

    txt = plus.plan_age_text()
    check("عنوان العمر", "ملفات قاعدة في خطتك" in txt, txt[:200])
    check("فيه العدد", "2" in txt, txt[:300])
    check("فيه الأقدم", "الوضوء" in txt, txt[:500])
    check("فيه النصيحة", "/planmove" in txt or "/planclear" in txt, txt[:700])

    out = plus.handle_command("/planage")
    check("أمر planage", out and "ملفات قاعدة في خطتك" in out[0], (out or [None])[0])
    out = plus.handle_command("/عمر_خطتي")
    check("الاسم العربي للعمر", out and "ملفات قاعدة في خطتك" in out[0], (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه focuslast", "/focuslast" in h, "")
    check("الدليل فيه planage", "/planage" in h, "")
    check("مفيش تكرار", h.count("/focuslast") == 1 and h.count("/planage") == 1, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات كرر آخر جلسة وعمر الخطة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
