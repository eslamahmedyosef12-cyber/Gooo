#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /doubtby + /sessionstart في البوت الخاص."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-db-")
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
    t = plus.now_local().date()

    # ---------- 1) أسئلتك مادة بمادة
    txt = plus.doubt_by_text(plus.load())
    check("من غير أسئلة بيقول", "/doubt fiqh" in txt, txt[:200])

    st = plus.load()
    st["doubts"] = [
        {"d": t.isoformat(), "sid": "fiqh", "q": "س١", "done": ""},
        {"d": t.isoformat(), "sid": "fiqh", "q": "س٢", "done": ""},
        {"d": t.isoformat(), "sid": "alg", "q": "س٣", "done": t.isoformat()},
    ]
    plus.save(st)

    rows = plus.doubt_by_rows(plus.load())
    check("مادتين", len(rows) == 2, rows)
    check("الفقه الأول", rows[0]["sid"] == "fiqh", rows[0])
    check("الفقه ٢ مفتوح", rows[0]["open"] == 2, rows[0])
    check("الجبر ١ مقفول", rows[1]["done"] == 1, rows[1])
    txt = plus.doubt_by_text(plus.load())
    check("النص فيه الفقه", "الفقه" in txt, txt[:400])
    check("النص فيه أكتر مادة", "أكتر مادة" in txt, txt[:400])

    # ---------- 2) بداية المذاكرة
    txt = plus.session_start_text(plus.load())
    check("من غير جلسات بيقول", "/focus 25" in txt, txt[:160])

    st = plus.load()
    st["sessions_log"] = [
        {"ts": t.isoformat() + "T09:30:00", "min": 25},
        {"ts": t.isoformat() + "T20:00:00", "min": 25},
        {"ts": (t - dt.timedelta(days=1)).isoformat() + "T22:15:00", "min": 25},
    ]
    plus.save(st)

    rows = plus.session_start_rows(plus.load())
    check("يومين", len(rows) == 2, rows)
    check("النهاردة ٩:٣٠", rows[0]["hour"] == 9 and rows[0]["minute"] == 30, rows[0])
    txt = plus.session_start_text(plus.load())
    check("النص فيه أول جلسة", "أول جلسة" in txt, txt[:400])
    check("النص فيه متوسط", "متوسط بدايتك" in txt, txt[:500])
    check("بيحذر من التأخير", "٩ بالليل" in txt, txt[:600])

    res = plus.handle_command("/doubtby")
    check("أمر المواد شغال", bool(res and res[0]), res)
    res2 = plus.handle_command("/sessionstart")
    check("أمر البداية شغال", bool(res2 and res2[0]), res2)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات الأسئلة بالمواد وبداية المذاكرة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
