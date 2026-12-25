#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: بريف النهارده /brief + سلسلة المراجعة /reviewstreak (البوت الخاص).

    python yosefbot/tests/brief_reviewstreak_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-br-")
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

    # ---------- بريف النهارده
    st["exams"] = {"alg": iso(4), "fiqh": iso(20)}
    st["streak"] = 5
    plus.save(st)
    st = plus.load()

    d = plus.brief(st)
    check("أقرب امتحان الجبر", d["exam"] and d["exam"]["sid"] == "alg", d["exam"])
    check("فاضل ٤ أيام", d["exam"] and d["exam"]["days"] == 4, d["exam"])
    check("السلسلة ٥", d["streak"] == 5, d["streak"])
    check("فيه ملفات خطة", len(d["plan"]) > 0, d["plan"])

    txt = plus.brief_text(st)
    check("النص فيه أقرب امتحان", "أقرب امتحان" in txt, txt[:400])
    check("النص فيه السلسلة", "سلسلتك" in txt, txt[:400])
    check("النص فيه البطاقات", "بطاقات" in txt, txt[:600])
    check("النص فيه الطلب للطاقة", "/mood" in txt, txt[:700])

    st["mood"] = {plus.today(): 4}
    plus.save(st)
    st = plus.load()
    txt = plus.brief_text(st)
    check("النص فيه الطاقة", "طاقتك" in txt, txt[:700])

    # ---------- سلسلة المراجعة
    txt = plus.review_streak_text(st)
    check("من غير مراجعة", "لسه ما راجعتش" in txt, txt[:250])

    st["notes"] = {"fiqh::درس 1": "ملاحظة", "alg::درس 1": "ملاحظة ٢"}
    st["notes_srs"] = {
        "fiqh::درس 1": {"due": iso(1), "reps": 2, "last": plus.today()},
        "alg::درس 1": {"due": iso(1), "reps": 1, "last": iso(-1)},
    }
    plus.save(st)
    st = plus.load()

    d = plus.review_streak(st=st)
    check("سلسلة يومين", d["streak"] == 2, d)
    check("راجع النهارده", d["today"] is True, d)
    check("يومين مسجلين", d["days"] == 2, d["days"])

    txt = plus.review_streak_text(st)
    check("النص فيه السلسلة", "سلسلتك" in txt, txt[:300])
    check("النص فيه راجعت النهارده", "راجعت النهارده" in txt, txt[:400])

    st["notes_srs"] = {
        "fiqh::درس 1": {"due": iso(1), "reps": 2, "last": iso(-1)},
        "alg::درس 1": {"due": iso(1), "reps": 1, "last": iso(-2)},
    }
    plus.save(st)
    st = plus.load()
    d = plus.review_streak(st=st)
    check("مش راجع النهارده", d["today"] is False, d)
    check("السلسلة لسه يومين", d["streak"] == 2, d)
    txt = plus.review_streak_text(st)
    check("النص بيحذر", "لسه ما راجعتش النهارده" in txt, txt[:500])

    st["notes_srs"] = {"fiqh::درس 1": {"due": iso(1), "reps": 2, "last": iso(-5)}}
    plus.save(st)
    st = plus.load()
    check("سلسلة اتقطعت", plus.review_streak(st=st)["streak"] == 0,
          plus.review_streak(st=st))

    # ---------- الأوامر موصولة
    for cmd in ("/brief", "/reviewstreak"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, bool(res) and bool(res[0]), (res or [""])[0][:80])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات البريف وسلسلة المراجعة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
