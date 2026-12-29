#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examhelp و /doubtweek في البوت الخاص."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-eh-")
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
    ])
    d0 = dt.date.fromisoformat(plus.today())

    txt = plus.exam_help_text()
    check("فيه مسار الامتحان", "مسار الامتحان" in txt, txt[:100])
    for cmd in ("/exam", "/examready", "/exammorning", "/examafter", "/examresult",
                "/examfeel", "/kitcheck"):
        check("فيه %s" % cmd, cmd in txt, txt[:600])

    txt = plus.doubt_week_text(plus.load())
    check("من غير أسئلة بيقول", "مسجلتش أسئلة" in txt, txt[:140])

    st = plus.load()
    st["doubts"] = [
        {"d": (d0 - dt.timedelta(days=1)).isoformat(), "sid": "fiqh", "q": "أ", "done": ""},
        {"d": (d0 - dt.timedelta(days=2)).isoformat(), "sid": "fiqh", "q": "ب", "done": ""},
        {"d": (d0 - dt.timedelta(days=9)).isoformat(), "sid": "fiqh", "q": "ج", "done": plus.today()},
        {"d": (d0 - dt.timedelta(days=60)).isoformat(), "sid": "fiqh", "q": "قديم", "done": ""},
    ]
    plus.save(st)

    rows = plus.doubt_week(plus.load())
    check("فيه أسابيع", len(rows) >= 2, rows)
    check("القديم مستبعد", all(r["n"] >= 1 for r in rows), rows)
    total = sum(r["n"] for r in rows)
    check("مجموع الأسئلة 3", total == 3, (total, rows))
    txt = plus.doubt_week_text(plus.load())
    check("النص فيه المفتوح", "مفتوح دلوقتي" in txt, txt[:400])
    check("النص فيه أسبوع", "W" in txt, txt[:400])

    res = plus.handle_command("/examhelp")
    check("أمر المسار شغال", bool(res and res[0]), (res[0][:60] if res else ""))
    res2 = plus.handle_command("/doubtweek")
    check("أمر الأسئلة شغال", bool(res2 and res2[0]), (res2[0][:60] if res2 else ""))

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات مسار الامتحان والأسئلة الأسبوعية ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
