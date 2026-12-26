#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: سلسلة إغلاق الغلطات /mbstreak + ابدأ إيه دلوقتي /startnow (البوت الخاص).

    python yosefbot/tests/mbstreak_startnow_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-mbs-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس %d" % i} for i in range(1, 5)]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس %d" % i} for i in range(1, 3)]},
    ])
    st = plus.load()
    td = plus.now_local().date()
    iso = lambda i: (td + dt.timedelta(days=i)).isoformat()  # noqa: E731

    # ---------- سلسلة إغلاق الغلطات
    check("من غير غلطات", "مفيش غلطات في البنك" in plus.mb_streak_text(st),
          plus.mb_streak_text(st)[:200])

    st["mistake_bank"] = [
        {"d": iso(-3), "sid": "fiqh", "what": "غلطة ١", "why": "", "fixed": iso(0)},
        {"d": iso(-4), "sid": "alg", "what": "غلطة ٢", "why": "", "fixed": iso(-1)},
        {"d": iso(-5), "sid": "alg", "what": "غلطة ٣", "why": "", "fixed": ""},
    ]
    plus.save(st)
    st = plus.load()

    d = plus.mb_streak(st)
    check("سلسلة يومين", d["streak"] == 2, d)
    check("قفل النهارده", d["today"] is True, d)
    check("٣ أيام إغلاق", d["days"] == 2, d["days"])
    check("أطول سلسلة ٢", d["best"] == 2, d["best"])

    txt = plus.mb_streak_text(st)
    check("النص فيه السلسلة", "سلسلتك" in txt, txt[:300])
    check("النص فيه قفلت النهارده", "قفلت غلطة النهارده" in txt, txt[:400])
    check("النص فيه مفتوح", "مفتوح عندك" in txt, txt[:500])

    st["mistake_bank"] = [
        {"d": iso(-5), "sid": "alg", "what": "غلطة ٣", "why": "", "fixed": iso(-1)},
        {"d": iso(-6), "sid": "alg", "what": "غلطة ٤", "why": "", "fixed": ""},
    ]
    plus.save(st)
    st = plus.load()
    d = plus.mb_streak(st)
    check("مش مقفول النهارده", d["today"] is False, d)
    check("السلسلة يوم واحد", d["streak"] == 1, d)
    txt = plus.mb_streak_text(st)
    check("النص بيحث على الإغلاق", "لسه ما قفلتش" in txt, txt[:500])

    # ---------- ابدأ إيه دلوقتي
    st["items"] = {"fiqh::درس 1": {"hard": True}}
    st["exams"] = {"alg": iso(3)}
    plus.save(st)
    st = plus.load()

    d = plus.start_now(st)
    check("فيه اختيار", d["chosen"] is not None, d)
    check("من مادة الامتحان", d["chosen"][0] == "alg", d["chosen"])
    txt = plus.start_now_text(st)
    check("النص فيه ابدأ بـ", "ابدأ بـ" in txt, txt[:400])
    check("النص فيه السبب", "امتحان" in txt, txt[:500])

    st["exams"] = {}
    plus.save(st)
    st = plus.load()
    d = plus.start_now(st)
    check("من غير امتحان: الصعب الأول", d["chosen"] is not None, d)
    check("السبب صعب", "صعب" in d["reason"], d)

    st["items"] = {}
    st["mood"] = {plus.today(): 2}
    plus.save(st)
    st = plus.load()
    txt = plus.start_now_text(st)
    check("النص فيه طاقة واطية", "طاقتك واطية" in txt, txt[:500])

    # ---------- الأوامر موصولة
    for cmd in ("/mbstreak", "/startnow"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, bool(res) and bool(res[0]), (res or [""])[0][:80])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات سلسلة الغلطات والبداية ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
