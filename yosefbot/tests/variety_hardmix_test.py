#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: تنويع موادك /variety + الصعب لكل مادة /hardmix (البوت الخاص).

    python yosefbot/tests/variety_hardmix_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-vh-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس %d" % i} for i in range(1, 6)]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس %d" % i} for i in range(1, 4)]},
    ])
    st = plus.load()
    td = plus.now_local().date()
    iso = lambda i: (td + dt.timedelta(days=i)).isoformat()  # noqa: E731

    # ---------- تنويع موادك
    txt = plus.variety_text(st)
    check("من غير شغل", "مفيش ملفات مخلّصة" in txt, txt[:250])

    st["items"] = {
        "fiqh::درس 1": {"done": iso(-1)}, "fiqh::درس 2": {"done": iso(-2)},
        "fiqh::درس 3": {"done": iso(-3)}, "alg::درس 1": {"done": iso(-2)},
        "fiqh::درس 4": {"done": iso(-30)},
    }
    plus.save(st)
    st = plus.load()

    d = plus.variety(st, 7)
    check("٤ ملفات", d["total"] == 4, d["total"])
    check("مادتين", d["touched"] == 2, d["touched"])
    check("الفقه ٣", d["rows"][0]["n"] == 3, d["rows"][0])
    check("الفقه ٧٥٪", d["rows"][0]["pct"] == 75, d["rows"][0])
    check("الملف القديم مش محسوب", sum(r["n"] for r in d["rows"]) == 4, d["rows"])

    txt = plus.variety_text(st)
    check("النص فيه العدد", "4" in txt, txt[:300])
    check("النص فيه الفقه", "الفقه" in txt, txt[:400])
    check("النص فيه تنويع", "نوّع" in txt or "مادة واحدة" in txt, txt[:500])

    st["items"] = {"alg::درس 1": {"done": iso(-1)}, "alg::درس 2": {"done": iso(-2)}}
    plus.save(st)
    st = plus.load()
    txt = plus.variety_text(st)
    check("مادة واحدة بس", "مادة واحدة بس" in txt, txt[:400])

    # ---------- الصعب لكل مادة
    txt = plus.hard_mix_text(st)
    check("من غير صعب", "مفيش ملفات معلّمة صعبة" in txt, txt[:250])

    st["items"] = {
        "fiqh::درس 1": {"hard": True, "done": iso(-3)},
        "fiqh::درس 2": {"hard": True},
        "fiqh::درس 3": {"hard": True},
        "alg::درس 1": {"hard": True, "done": iso(-1)},
    }
    plus.save(st)
    st = plus.load()

    rows = {r["sid"]: r for r in plus.hard_mix(st)}
    check("مادتين", len(rows) == 2, rows)
    check("الفقه ٢ مفتوح", rows["fiqh"]["open"] == 2, rows["fiqh"])
    check("الفقه ١ خلص", rows["fiqh"]["done"] == 1, rows["fiqh"])
    check("الجبر خلص كله", rows["alg"]["open"] == 0 and rows["alg"]["done"] == 1, rows["alg"])
    check("الفقه الأول", plus.hard_mix(st)[0]["sid"] == "fiqh", plus.hard_mix(st)[0])
    check("عدد ملفات الفقه ٥", rows["fiqh"]["total_files"] == 5, rows["fiqh"])

    txt = plus.hard_mix_text(st)
    check("النص فيه الإجمالي", "الصعب كله" in txt, txt[:300])
    check("النص فيه النسبة", "من ملفاتها صعب" in txt, txt[:500])
    check("النص فيه ابدأ", "ابدأ بـ" in txt, txt[:600])

    st["items"] = {"fiqh::درس 1": {"hard": True, "done": iso(-1)}}
    plus.save(st)
    st = plus.load()
    txt = plus.hard_mix_text(st)
    check("خلّص كل الصعب", "خلّصت كل الصعب" in txt, txt[:400])

    # ---------- الأوامر موصولة
    for cmd in ("/variety", "/hardmix"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, bool(res) and bool(res[0]), (res or [""])[0][:80])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات التنويع والصعب لكل مادة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
