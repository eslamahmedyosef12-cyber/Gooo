#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: وقتك مقابل حجم موادك /sessionmix + خلصت وماراجعتهاش /neverreviewed.

    python yosefbot/tests/sessionmix_neverreviewed_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-sm-")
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
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}]},
    ])

    # ---------- فاضي
    st = plus.load()
    check("وقت فاضي", "مفيش جلسات" in plus.session_mix_text(st), plus.session_mix_text(st)[:150])
    check("مراجعة فاضية", "كل ملف خلصته دخل المراجعة" in plus.never_reviewed_text(st),
          plus.never_reviewed_text(st)[:150])

    # ---------- نزرع
    st = plus.load()
    st["sessions_log"] = [
        {"ts": day(0) + "T09:00:00", "min": 10, "sid": "fiqh", "item": "الوضوء"},
        {"ts": day(1) + "T09:00:00", "min": 30, "item": "المعادلات"},
    ]
    st["items"] = {
        "fiqh::الوضوء": {"done": day(5), "reviews": 0},
        "fiqh::الصلاة": {"done": day(3), "reviews": 2},
        "alg::المعادلات": {"done": day(8), "reviews": 0},
    }
    plus.save(st)

    # ---------- /sessionmix
    rows, total = plus.session_mix_rows(None, 30)
    by = {r["sid"]: r for r in rows}
    check("الإجمالي", total == 40, total)
    check("الفقه ٢٥٪", int(round(by["fiqh"]["share"])) == 25, by["fiqh"])
    check("الفقه ٧٥٪ ملفات", int(round(by["fiqh"]["fileshare"])) == 75, by["fiqh"])
    check("الجبر ٧٥٪ وقت", int(round(by["alg"]["share"])) == 75, by["alg"])
    check("الفجوة سالبة للفقه", by["fiqh"]["gap"] < 0, by["fiqh"])

    txt = plus.session_mix_text()
    check("عنوان المزيج", "وقتك مقابل حجم موادك" in txt, txt[:200])
    check("فيه النسبة", "25%" in txt and "75%" in txt, txt[:400])
    check("فيه التحذير", "ادّيها جلسة" in txt, txt[:600])

    # ---------- /neverreviewed
    nr = plus.never_reviewed_rows()
    titles = [r["title"] for r in nr]
    check("ملفين من غير مراجعة", len(nr) == 2, nr)
    check("فيه المعادلات", "المعادلات" in titles, titles)
    check("الصلاة مستبعدة", "الصلاة" not in titles, titles)
    check("الأقدم الأول", nr[0]["title"] == "المعادلات", nr[0])

    ntxt = plus.never_reviewed_text()
    check("عنوان المراجعة", "خلصت وماراجعتهاش" in ntxt, ntxt[:200])
    check("فيه العدد", "<b>2</b> ملف" in ntxt, ntxt[:300])
    check("فيه أقدمهم", "أقدمهم" in ntxt, ntxt[:500])

    # ---------- الكل اتراجع
    st = plus.load()
    for k in list((st.get("items") or {}).keys()):
        st["items"][k]["reviews"] = 1
    plus.save(st)
    check("كله اتراجع", "كل ملف خلصته دخل المراجعة" in plus.never_reviewed_text(),
          plus.never_reviewed_text()[:200])

    # ---------- من الأوامر
    out = plus.handle_command("/sessionmix")
    check("أمر sessionmix", out and "وقتك مقابل حجم موادك" in out[0], (out or [None])[0])
    out = plus.handle_command("/وقتي_وحجم_موادي")
    check("العربي مزيج", out and "وقتك مقابل حجم موادك" in out[0], (out or [None])[0])
    out = plus.handle_command("/neverreviewed")
    check("أمر neverreviewed", out and "خلصت وماراجعتهاش" in out[0], (out or [None])[0])
    out = plus.handle_command("/خلصت_وماراجعتهاش")
    check("العربي مراجعة", out and "خلصت وماراجعتهاش" in out[0], (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه sessionmix", "/sessionmix" in h, "")
    check("الدليل فيه neverreviewed", "/neverreviewed" in h, "")
    check("مفيش تكرار", h.count("/sessionmix") == 1 and h.count("/neverreviewed") == 1, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات توزيع الوقت والمراجعة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
