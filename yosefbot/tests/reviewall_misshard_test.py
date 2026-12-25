#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار طابور المراجعة /reviewall و صعب وغلطت فيه /misshard (البوت الخاص).

    python yosefbot/tests/reviewall_misshard_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-rm2-")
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
    st["items"] = {}
    st["misses"] = []
    plus.save(st)

    d = dt.date.fromisoformat(plus.today())

    # ---------- طابور المراجعة
    rows = plus.review_all()
    check("مفيش مستحق", rows == [], rows)
    text = plus.review_all_text()
    check("النص بيقول مفيش", "مفيش ملفات مستحقة" in text, text[:200])

    st = plus.load()
    st["items"][plus.key("fiqh", "درس 1")] = {
        "done": plus.today(), "next": (d - dt.timedelta(days=5)).isoformat(), "hard": True}
    st["items"][plus.key("fiqh", "درس 2")] = {
        "done": plus.today(), "next": (d - dt.timedelta(days=1)).isoformat()}
    st["items"][plus.key("alg", "درس 1")] = {
        "done": plus.today(), "next": (d + dt.timedelta(days=3)).isoformat()}
    st["items"][plus.key("alg", "درس 2")] = {"done": ""}
    plus.save(st)

    rows = plus.review_all()
    check("٢ مستحقين", len(rows) == 2, rows)
    check("الأقدم الأول", rows[0]["title"] == "درس 1", rows)
    check("فيه صعب", rows[0]["hard"] is True, rows[0])
    check("المستقبلي مش موجود", all(r["title"] != "درس 1" or r["sid"] != "alg" for r in rows), rows)

    text = plus.review_all_text()
    check("النص فيه العدد", "2" in text, text[:300])
    check("النص فيه صعب", "صعب" in text, text)
    check("النص فيه review", "/review" in text, text)

    # ---------- صعب وغلطت فيه
    check("مفيش صعب وغلط", plus.miss_hard() == [], plus.miss_hard())
    text = plus.miss_hard_text()
    check("النص بيطلب تعليم صعب", "/hard fiqh" in text, text[:250])

    plus.add_miss("fiqh", "غفلة", "درس 1")
    plus.add_miss("fiqh", "غفلة", "درس 1")
    plus.add_miss("alg", "نسيان", "درس 1")   # مش معلّم صعب

    rows = plus.miss_hard()
    check("واحد بس", len(rows) == 1, rows)
    check("هو درس 1 فقه", rows[0]["file"] == "درس 1" and rows[0]["sid"] == "fiqh", rows[0])
    check("٢ غلطة", rows[0]["n"] == 2, rows[0])
    check("معلّم خلص", rows[0]["done"] is True, rows[0])

    text = plus.miss_hard_text()
    check("النص فيه العدد", "1" in text, text[:300])
    check("النص فيه نصيحة", "💡" in text, text)

    # ---------- الأوامر
    res = plus.handle_command("/reviewall")
    check("الأمر /reviewall شغال", res and res[0] and "طابور المراجعة" in res[0],
          (res or [None])[0])
    res = plus.handle_command("/misshard")
    check("الأمر /misshard شغال", res and res[0] and "صعب + غلطت فيه" in res[0],
          (res or [None])[0])

    hl = plus.help_text()
    for cmd in ("/reviewall", "/misshard"):
        check("الدليل فيه %s" % cmd, cmd in hl, hl[:200])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات طابور المراجعة والصعب اللي غلطت فيه ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
