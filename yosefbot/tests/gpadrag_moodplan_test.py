#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: مين بتنزّل معدلك /gpadrag + خطة على حسب طاقتك /moodplan (البوت الخاص).

    python yosefbot/tests/gpadrag_moodplan_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-gd-")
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

    # ---------- مين بتنزّل المعدل
    check("من غير درجات", "مفيش درجات كفاية" in plus.gpa_drag_text(st),
          plus.gpa_drag_text(st)[:200])

    st["grades"] = {
        "fiqh": [{"s": 18, "m": 20, "w": 40, "t": "", "d": iso(-3)}],
        "alg": [{"s": 6, "m": 10, "w": 60, "t": "", "d": iso(-2)}],
    }
    plus.save(st)
    st = plus.load()

    d = plus.gpa_drag(st)
    check("المعدل = gpa_value", abs(d["gpa"] - plus.gpa_value(st)) < 1e-9, d["gpa"])
    rows = {r["k"]: r for r in d["rows"]}
    check("الفقه بترفعه", rows["fiqh"]["effect"] > 0, rows["fiqh"])
    check("الجبر بتنزّله", rows["alg"]["effect"] < 0, rows["alg"])
    check("الأول في الترتيب = الجبر", d["rows"][0]["k"] == "alg", d["rows"][0])
    check("مجموع التأثير صفر", abs(sum(r["effect"] for r in d["rows"])) < 1e-6,
          sum(r["effect"] for r in d["rows"]))

    txt = plus.gpa_drag_text(st)
    check("النص فيه المعدل", "معدلك الحالي" in txt, txt[:300])
    check("النص فيه بتنزّله", "بتنزّله" in txt, txt[:400])
    check("النص فيه بترفعه", "بترفعه" in txt, txt[:500])
    check("النص فيه أكتر مادة", "بتنزّل معدلك أكتر" in txt, txt[:600])

    # ---------- خطة على حسب طاقتك
    check("فيه ملفات في الخطة", len(plus.mood_plan(st)["items"]) > 0,
          plus.mood_plan(st)["items"])
    check("من غير طاقة النص بيطلبها", "/mood" in plus.mood_plan_text(st),
          plus.mood_plan_text(st)[:300])

    st["exams"] = {"fiqh": iso(3), "alg": iso(20)}
    st["items"] = {"fiqh::درس 1": {"hard": True}}
    st["mood"] = {plus.today(): 2}
    plus.save(st)
    st = plus.load()

    d = plus.mood_plan(st)
    check("الطاقة ٢", d["mood"] == 2, d["mood"])
    check("الوضع خفيف", d["mode"] == "light", d["mode"])
    check("فيه ملفات", len(d["items"]) > 0, d["items"])
    hard_flags = [it["hard"] for it in d["items"]]
    check("السهل قبل الصعب", hard_flags == sorted(hard_flags), hard_flags)

    txt = plus.mood_plan_text(st)
    check("النص فيه الطاقة", "طاقتك النهارده" in txt, txt[:300])
    check("النص فيه ابدأ بالسهل", "ابدأ بالسهل" in txt, txt[:400])

    st["mood"] = {plus.today(): 5}
    plus.save(st)
    st = plus.load()
    d = plus.mood_plan(st)
    check("طاقة ٥ = ثقيل", d["mode"] == "heavy", d["mode"])
    txt = plus.mood_plan_text(st)
    check("النص فيه ابدأ بالصعب", "ابدأ بالصعب" in txt, txt[:400])

    st["mood"] = {}
    plus.save(st)
    st = plus.load()
    d = plus.mood_plan(st)
    check("من غير طاقة = عادي", d["mode"] == "normal" and d["mood"] is None, d)
    txt = plus.mood_plan_text(st)
    check("النص بيطلب الطاقة", "/mood" in txt, txt[:300])

    # ---------- الأوامر موصولة
    for cmd in ("/gpadrag", "/moodplan"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, bool(res) and bool(res[0]), (res or [""])[0][:80])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات المعدل والخطة على حسب الطاقة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
