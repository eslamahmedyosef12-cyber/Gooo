#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /doubtclean و /targetkeep في البوت الخاص."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-dc-")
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
    d0 = dt.date.fromisoformat(plus.today())

    txt = plus.doubt_clean_text()
    check("من غير أسئلة بيقول", "مفيش أسئلة" in txt, txt[:140])

    st = plus.load()
    st["doubts"] = [
        {"d": (d0 - dt.timedelta(days=20)).isoformat(), "sid": "fiqh", "q": "قديم", "done": ""},
        {"d": (d0 - dt.timedelta(days=20)).isoformat(), "sid": "alg", "q": "قديم ٢", "done": ""},
        {"d": (d0 - dt.timedelta(days=1)).isoformat(), "sid": "fiqh", "q": "جديد", "done": ""},
    ]
    plus.save(st)

    d, _e = plus.doubt_clean(days=14, st=plus.load())
    check("قفل القديمين", d["closed"] == 2, d)
    check("فاضل واحد", d["left"] == 1, d)
    st = plus.load()
    open_rows = [r for r in (st.get("doubts") or []) if not r.get("done")]
    check("الجديد لسه مفتوح", len(open_rows) == 1 and open_rows[0]["q"] == "جديد", open_rows)

    st = plus.load()
    st["doubts"].append({"d": (d0 - dt.timedelta(days=30)).isoformat(),
                         "sid": "alg", "q": "قديم جدًا", "done": ""})
    plus.save(st)
    d, _e = plus.doubt_clean("fiqh", 14, st=plus.load())
    check("بمادة محددة مفيش قديم", d["closed"] == 0, d)
    d, _e = plus.doubt_clean("alg", 14, st=plus.load())
    check("بالمادة التانية قفل واحد", d["closed"] == 1, d)

    txt = plus.doubt_clean_text("alg", 14, plus.load())
    check("النص فيه القفل", "قفلت" in txt or "مفيش أسئلة" in txt, txt[:200])

    d, err = plus.doubt_clean("xxx", 14, st=plus.load())
    check("مادة غلط مرفوضة", d is None, err)

    # ثبات الهدف
    txt = plus.target_keep_text(plus.load())
    check("من غير أهداف بيقول", "مفيش أهداف" in txt, txt[:140])

    st = plus.load()
    st["targets"]["fiqh"] = 70
    st["grades"]["fiqh"] = [
        {"s": 16, "m": 20, "w": 0, "t": "اختبار", "d": (d0 - dt.timedelta(days=1)).isoformat()},
        {"s": 15, "m": 20, "w": 0, "t": "اختبار", "d": (d0 - dt.timedelta(days=8)).isoformat()},
        {"s": 15, "m": 20, "w": 0, "t": "اختبار", "d": (d0 - dt.timedelta(days=15)).isoformat()},
    ]
    st["targets"]["alg"] = 90
    st["grades"]["alg"] = [
        {"s": 12, "m": 20, "w": 0, "t": "اختبار", "d": (d0 - dt.timedelta(days=1)).isoformat()},
    ]
    plus.save(st)

    rows = plus.target_keep(plus.load())
    f = [r for r in rows if r["sid"] == "fiqh"][0]
    a = [r for r in rows if r["sid"] == "alg"][0]
    check("الفقه فوق الهدف", f["above"] >= 2, f)
    check("الجبر تحت الهدف", a["above"] == 0, a)
    check("فيه أسابيع", f["weeks"] >= 2, f)

    txt = plus.target_keep_text(plus.load())
    check("النص فيه الفقه", "الفقه" in txt, txt[:300])
    check("النص فيه أسبوع", "أسبوع" in txt, txt[:300])

    res = plus.handle_command("/doubtclean")
    check("أمر التنضيف شغال", bool(res and res[0]), (res[0][:60] if res else ""))
    res2 = plus.handle_command("/targetkeep")
    check("أمر الثبات شغال", bool(res2 and res2[0]), (res2[0][:60] if res2 else ""))

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات تنضيف الأسئلة وثبات الهدف ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
