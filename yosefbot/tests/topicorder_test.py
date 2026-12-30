#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /topicorder (ترتيب مراجعة المواضيع) + /subjdrop (وقت المواد أسبوع بأسبوع)."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-topic-")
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

    # ---------- ١) مفيش مواضيع
    txt = plus.topic_order_text(plus.load())
    check("مفيش مواضيع", "/topic" in txt, txt[:250])

    # ---------- ٢) مواضيع بثقة مختلفة
    st = plus.load()
    st["topics"] = {"fiqh": {"الوضوء": {"c": 5, "d": "2026-12-20"},
                             "الصلاة": {"c": 2, "d": "2026-12-25"},
                             "الزكاة": {"c": 3, "d": "2026-12-28"}}}
    plus.save(st)

    d = plus.topic_order_rows("fiqh", plus.load())
    check("٣ مواضيع", len(d["rows"]) == 3, d)
    check("الأضعف الأول", d["rows"][0]["topic"] == "الصلاة", d["rows"])
    check("الأقوى الآخر", d["rows"][-1]["topic"] == "الوضوء", d["rows"])

    txt = plus.topic_order_text(plus.load(), "fiqh")
    check("النص فيه اسم المادة", "الفقه" in txt, txt[:300])
    check("النص فيه ابدأ بـ", "ابدأ بـ" in txt, txt[:500])
    check("النص فيه الصلاة", "الصلاة" in txt, txt[:500])

    # ---------- ٣) مادة بدون مواضيع
    txt = plus.topic_order_text(plus.load(), "alg")
    check("مادة فاضية", "مفيش مواضيع مسجلة" in txt, txt[:250])

    # ---------- ٤) وقت المواد أسبوع بأسبوع
    t = plus.now_local().date()
    this_mon = t - dt.timedelta(days=t.weekday())
    prev_mon = this_mon - dt.timedelta(days=7)
    st = plus.load()
    st["subj_day"] = {
        "fiqh::%s" % this_mon.isoformat(): 30,
        "alg::%s" % this_mon.isoformat(): 10,
        "fiqh::%s" % prev_mon.isoformat(): 60,
        "alg::%s" % prev_mon.isoformat(): 90,
    }
    plus.save(st)

    rows = plus.subj_drop_rows(plus.load())
    check("مادتين", len(rows) == 2, rows)
    check("اللي قل الأول", rows[0]["sid"] == "alg", rows)
    check("الجبر قل ٨٠", rows[0]["diff"] == -80, rows[0])
    check("الفقه ٣٠ النهارده", [r for r in rows if r["sid"] == "fiqh"][0]["now"] == 30, rows)

    txt = plus.subj_drop_text(plus.load())
    check("النص فيه تحذير", "وقتك قل في" in txt, txt[:500])
    check("النص فيه الجبر", "الجبر" in txt, txt[:500])

    # ---------- ٥) مفيش بيانات وقت
    st = plus.load()
    st["subj_day"] = {}
    plus.save(st)
    txt = plus.subj_drop_text(plus.load())
    check("نص فاضي للوقت", "/subjtime" in txt, txt[:250])

    # ---------- ٦) الأوامر شغالة
    st = plus.load()
    st["topics"] = {"fiqh": {"الصلاة": {"c": 2, "d": "2026-12-25"}}}
    st["subj_day"] = {"fiqh::%s" % this_mon.isoformat(): 20}
    plus.save(st)
    res = plus.handle_command("/topicorder")
    check("أمر ترتيب المواضيع شغال", bool(res and res[0]), res)
    res2 = plus.handle_command("/subjdrop")
    check("أمر تغيّر الوقت شغال", bool(res2 and res2[0]), res2)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات ترتيب المواضيع وتغيّر الوقت ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
