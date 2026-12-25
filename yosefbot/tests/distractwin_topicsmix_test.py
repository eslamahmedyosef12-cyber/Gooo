#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: مشتتاتك أسبوع بأسبوع /distractwin + خريطة مواضيعك /topicsmix (البوت الخاص).

    python yosefbot/tests/distractwin_topicsmix_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-dv-")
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

    # ---------- مشتتاتك أسبوع بأسبوع
    check("من غير مشتتات", "مفيش مشتتات مسجلة" in plus.distract_week_text(st),
          plus.distract_week_text(st)[:200])

    st["distractions"] = [
        {"d": iso(0), "t": iso(0) + "T22:00:00", "w": "الموبايل", "m": 15},
        {"d": iso(-1), "t": iso(-1) + "T21:00:00", "w": "الموبايل", "m": 10},
        {"d": iso(-2), "t": iso(-2) + "T12:00:00", "w": "كلام", "m": 5},
        {"d": iso(-8), "t": iso(-8) + "T20:00:00", "w": "يوتيوب", "m": 30},
        {"d": iso(-9), "t": iso(-9) + "T20:00:00", "w": "يوتيوب", "m": 30},
        {"d": iso(-10), "t": iso(-10) + "T20:00:00", "w": "يوتيوب", "m": 20},
    ]
    plus.save(st)
    st = plus.load()

    rows = plus.distract_week(st=st)
    check("أسبوعين", len(rows) == 2, rows)
    check("الحالي ٣ مرات", rows[0]["n"] == 3, rows[0])
    check("الحالي ٣٠ دقيقة", rows[0]["minutes"] == 30, rows[0])
    check("أكتر سبب الموبايل", rows[0]["top"][0] == ("الموبايل", 2), rows[0]["top"])
    check("اللي فات ٣ مرات", rows[1]["n"] == 3, rows[1])
    check("اللي فات ٨٠ دقيقة", rows[1]["minutes"] == 80, rows[1])

    txt = plus.distract_week_text(st)
    check("النص فيه أسبوع", "أسبوع" in txt, txt[:400])
    check("النص فيه دقيقة", "دقيقة" in txt, txt[:400])
    check("النص فيه نفس العدد", "نفس عدد المشتتات" in txt, txt[:500])

    st["distractions"] = [{"d": iso(0), "t": iso(0) + "T20:00:00", "w": "يوتيوب", "m": 10},
                           {"d": iso(-8), "t": iso(-8) + "T20:00:00", "w": "يوتيوب", "m": 30},
                           {"d": iso(-9), "t": iso(-9) + "T20:00:00", "w": "كلام", "m": 30}]
    plus.save(st)
    st = plus.load()
    txt = plus.distract_week_text(st)
    check("النص فيه قلت", "قلت" in txt, txt[:400])

    # ---------- خريطة مواضيعك
    check("من غير مواضيع", "مفيش مواضيع مسجلة" in plus.topics_mix_text(st),
          plus.topics_mix_text(st)[:200])

    st["topics"] = {
        "fiqh": {"الوضوء": {"c": 2, "d": iso(-3)}, "الصلاة": {"c": 4, "d": iso(-2)},
                 "الزكاة": {"c": 3, "d": iso(-1)}},
        "alg": {"المعادلات": {"c": 1, "d": iso(-4)}},
    }
    plus.save(st)
    st = plus.load()

    rows = {r["sid"]: r for r in plus.topics_mix(st)}
    check("مادتين", len(rows) == 2, rows)
    check("الفقه ٣ مواضيع", rows["fiqh"]["n"] == 3, rows["fiqh"])
    check("الفقه متوسط ٣", abs(rows["fiqh"]["avg"] - 3.0) < 1e-9, rows["fiqh"])
    check("الفقه ضعيف واحد", rows["fiqh"]["weak"] == 1, rows["fiqh"])
    check("الجبر متوسط ١", abs(rows["alg"]["avg"] - 1.0) < 1e-9, rows["alg"])
    check("الأضعف أول", plus.topics_mix(st)[0]["sid"] == "alg", plus.topics_mix(st)[0])

    txt = plus.topics_mix_text(st)
    check("النص فيه الفقه", "الفقه" in txt, txt[:400])
    check("النص فيه أضعف مادة", "أضعف مادة" in txt, txt[:500])
    check("النص فيه topicplan", "topicplan" in txt, txt[:600])

    st["topics"] = {"fiqh": {"الوضوء": {"c": 5, "d": iso(-1)},
                             "الصلاة": {"c": 4, "d": iso(-1)},
                             "الزكاة": {"c": 4, "d": iso(-1)}}}
    plus.save(st)
    st = plus.load()
    txt = plus.topics_mix_text(st)
    check("النص فيه متوسط كويس", "متوسط ثقتك كويس" in txt, txt[:400])

    # ---------- الأوامر موصولة
    for cmd in ("/distractwin", "/topicsmix"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, bool(res) and bool(res[0]), (res or [""])[0][:80])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات المشتتات وخريطة المواضيع ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
