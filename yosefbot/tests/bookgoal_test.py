#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: هدف الصفحات /bookgoal + كلام المدرس الأسبوع ده /tnoteweek (البوت الخاص).

    python yosefbot/tests/bookgoal_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-bg2-")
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

    # مفيش هدف
    t = plus.book_goal_text()
    check("مفيش هدف", "مفيش هدف لسه" in t, t[:200])
    check("مفيش صفحات", plus.book_pages_today() == 0, plus.book_pages_today())

    ok, msg = plus.set_book_goal(10)
    check("اتحدد", ok and plus.load().get("book_goal") == 10, msg)
    check("حروف مرفوضة", plus.set_book_goal("س")[0] is False)
    check("سالب مرفوض", plus.set_book_goal(-1)[0] is False)
    check("كبير مرفوض", plus.set_book_goal(900)[0] is False)

    # صفحات النهارده
    plus.book_add("fiqh", "الفقه الميسر", 100)
    plus.book_set_page(1, 20)
    check("٢٠ النهارده", plus.book_pages_today() == 20, plus.book_pages_today())

    st = plus.load()
    st["book_log"].append({"d": (plus.now_local().date() - dt.timedelta(days=1)).isoformat(),
                           "name": "الفقه الميسر", "page": 5})
    st["books"][0]["page"] = 25
    plus.save(st)
    check("١٥ النهارده", plus.book_pages_today() == 15, plus.book_pages_today())

    t = plus.book_goal_text()
    check("فيه النسبة", "150%" in t, t[:300])
    check("خلص الهدف", "خلصت هدفك" in t, t[:400])

    # هدف أكبر
    plus.set_book_goal(60)
    t = plus.book_goal_text()
    check("فاضل", "فاضل" in t, t[:400])
    check("فيه الرقم", "45" in t, t[:400])

    # صفر يلغي
    ok, msg = plus.set_book_goal(0)
    check("اتلغى", ok and plus.load().get("book_goal") == 0, msg)

    # كلام المدرس الأسبوع ده
    t = plus.tnote_week_text()
    check("مفيش جديد", "مفيش ملاحظات جديدة" in t, t[:200])

    plus.tnote_add("fiqh", "ركز على أحكام السهو")
    plus.tnote_add("alg", "القانون العام مهم")
    st = plus.load()
    st["teacher_notes"].append({"d": (plus.now_local().date() - dt.timedelta(days=30)).isoformat(),
                                "sid": "fiqh", "t": "ملاحظة قديمة جدًا"})
    plus.save(st)

    rows = plus.tnote_week_rows(7)
    check("اتنين في الأسبوع", len(rows) == 2, rows)
    t = plus.tnote_week_text()
    check("فيه الفقه", "الفقه" in t, t[:500])
    check("فيه الجبر", "الجبر" in t, t[:500])
    check("القديم مش موجود", "قديمة جدًا" not in t, t[:600])
    check("فيه العدد", "2" in t, t[:600])

    # من الأوامر
    out = plus.handle_command("/bookgoal")
    check("أمر bookgoal", out and "هدف الصفحات" in out[0], (out or [None])[0])
    out = plus.handle_command("/bookgoal 15")
    check("أمر تعيين", out and "15" in out[0], (out or [None])[0])
    out = plus.handle_command("/tnoteweek")
    check("أمر tnoteweek", out and "كلام المدرس" in out[0], (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه bookgoal", "/bookgoal" in h)
    check("الدليل فيه tnoteweek", "/tnoteweek" in h)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات هدف-الصفحات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
