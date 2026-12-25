#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: الدرجة المطلوبة /needscore + بنك الغلطات زاد ولا اتصحح /mbwin (البوت الخاص).

    python yosefbot/tests/needscore_mbwin_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-ns-")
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
    ])
    st = plus.load()
    td = plus.now_local().date()
    iso = lambda i: (td + dt.timedelta(days=i)).isoformat()  # noqa: E731

    # ---------- الدرجة المطلوبة
    check("من غير أهداف", "مفيش أهداف درجات" in plus.need_score_text(st),
          plus.need_score_text(st)[:200])

    st["targets"] = {"fiqh": 90, "alg": 70}
    st["grades"] = {
        "fiqh": [{"s": 60, "m": 100, "w": 0, "t": "", "d": iso(-3)}],
        "alg": [{"s": 80, "m": 100, "w": 0, "t": "", "d": iso(-2)}],
    }
    plus.save(st)
    st = plus.load()

    rows = {r["sid"]: r for r in plus.need_score(st=st)}
    check("مادتين", len(rows) == 2, rows)
    check("الفقه متوسطه ٦٠", abs(rows["fiqh"]["cur"] - 60.0) < 1e-6, rows["fiqh"])
    check("الفقه محتاج ١٢٠", rows["fiqh"]["need"] is not None and rows["fiqh"]["need"] > 100,
          rows["fiqh"])
    check("الجبر فوق هدفه", rows["alg"]["cur"] >= rows["alg"]["target"], rows["alg"])

    txt = plus.need_score_text(st)
    check("النص فيه الفقه", "الفقه" in txt, txt[:400])
    check("النص فيه امتحان واحد مش كفاية", "امتحان واحد مش كفاية" in txt, txt[:500])
    check("النص فيه الجبر تمام", "فوق هدفك" in txt, txt[:500])

    st["targets"] = {"fiqh": 80}
    st["grades"] = {"fiqh": [{"s": 70, "m": 100, "w": 0, "t": "", "d": iso(-3)}]}
    plus.save(st)
    st = plus.load()
    r = plus.need_score("fiqh", st=st)[0]
    check("محتاج ٩٠", abs(r["need"] - 90.0) < 1e-6, r["need"])
    txt = plus.need_score_text(st)
    check("النص فيه ٩٠", "90" in txt, txt[:400])

    st["targets"] = {"fiqh": 80}
    st["grades"] = {}
    plus.save(st)
    st = plus.load()
    txt = plus.need_score_text(st)
    check("من غير درجات", "مفيش درجات كفاية" in txt, txt[:400])

    # ---------- بنك الغلطات: زاد ولا اتصحح
    txt = plus.mb_window_text(st)
    check("من غير غلطات", "مفيش غلطات في البنك" in txt, txt[:250])

    st["mistake_bank"] = [
        {"d": iso(0), "sid": "fiqh", "what": "غلطة جديدة", "why": "", "fixed": ""},
        {"d": iso(-2), "sid": "fiqh", "what": "غلطة تانية", "why": "", "fixed": ""},
        {"d": iso(-3), "sid": "alg", "what": "غلطة قديمة", "why": "", "fixed": iso(-1)},
        {"d": iso(-40), "sid": "alg", "what": "غلطة قديمة جدا", "why": "", "fixed": ""},
    ]
    plus.save(st)
    st = plus.load()

    d = plus.mb_window(st=st)
    check("٣ جداد", d["added"] == 3, d["added"])
    check("١ اتصحح", d["fixed"] == 1, d["fixed"])
    check("الصافي +٢", d["net"] == 2, d["net"])
    check("٣ مفتوحين", d["open"] == 3, d["open"])
    check("الفقه أكتر غلطات", d["by_subject"].get("fiqh") == 2, d["by_subject"])

    txt = plus.mb_window_text(st)
    check("النص فيه جديد", "جديد" in txt, txt[:300])
    check("النص فيه البنك بيكبر", "البنك بيكبر" in txt, txt[:400])
    check("النص فيه أكتر مادة", "أكتر مادة" in txt, txt[:500])

    st["mistake_bank"] = [
        {"d": iso(-2), "sid": "fiqh", "what": "غلطة", "why": "", "fixed": iso(0)},
        {"d": iso(-3), "sid": "alg", "what": "غلطة ٢", "why": "", "fixed": iso(0)},
    ]
    plus.save(st)
    st = plus.load()
    txt = plus.mb_window_text(st)
    check("النص فيه متعادل", "متعادل" in txt, txt[:400])

    # ---------- الأوامر موصولة
    for cmd in ("/needscore", "/mbwin"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, bool(res) and bool(res[0]), (res or [""])[0][:80])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الدرجة المطلوبة وبنك الغلطات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
