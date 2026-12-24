#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار بطاقات الملاحظات /flash وهدف الملفات الأسبوعي /wfiles (البوت الخاص).

    python yosefbot/tests/flash_wfiles_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-flash-")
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


def reset():
    st = plus.load()
    st["items"] = {}
    st["notes"] = {}
    st["notes_srs"] = {}
    st["files_week_goal"] = 0
    st["flash_current"] = ""
    plus.save(st)
    return plus.load()


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس %d" % i} for i in range(1, 4)]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس %d" % i} for i in range(1, 3)]},
    ])
    reset()

    # ---------- مفيش ملاحظات
    cards = plus.flash_cards()
    check("مفيش بطاقات", cards == [], cards)
    text, kb = plus.flash_text()
    check("النص بيشرح الفاضي", "مفيش ملاحظات" in text, text[:150])

    # ---------- ملاحظتين
    st = plus.load()
    st["notes"] = {"fiqh::درس 1": "الشروط السبعة للوضوء: النية، الإسلام، التمييز...",
                   "alg::درس 1": "قانون الجمع: أ+ب"}
    plus.save(st)

    cards = plus.flash_cards()
    check("بطاقتين", len(cards) == 2, cards)
    check("كلهم مستحقين النهارده", len(plus.flash_due()) == 2, plus.flash_due())
    st1 = plus.flash_stats()
    check("إحصائيات", st1["total"] == 2 and st1["due"] == 2 and st1["learned"] == 0, st1)

    text, kb = plus.flash_text()
    check("النص بيسأل", "أهم حاجة" in text or "افتكر" in text, text[:300])
    check("فيه زرار عارفها", "p:flash:ok" in str(kb), kb)
    check("فيه زرار مش فاكرها", "p:flash:no" in str(kb), kb)

    card = plus.flash_pick()
    check("البطاقة الأولى", card is not None and card["k"] in
          ("alg::درس 1", "fiqh::درس 1"), card)
    body, _kb = plus.flash_reveal(card)
    check("الكشف بيوري الملاحظة", "قانون الجمع" in body or "الشروط" in body, body[:200])

    # ---------- التقييم: عارفها → بعد ٣ أيام (reps=1 → 3؟) لازم يكون بعد FLASH_GAPS[0]=1
    key1 = card["k"]
    text, _kb = plus.flash_rate(key1, True)
    st = plus.load()
    rec = st["notes_srs"][key1]
    check("مراجعة واحدة", rec["reps"] == 1, rec)
    expect = (plus.now_local().date() + dt.timedelta(days=1)).isoformat()
    check("الموعد بكره", rec["due"] == expect, rec)
    check("فيه رسالة تمام", "تمام" in text, text[:120])
    check("الباقي بطاقة واحدة مستحقة", plus.flash_stats()["due"] == 1, plus.flash_stats())

    # ---------- مش فاكرها → ترجع النهارده
    nxt = plus.flash_pick()
    plus.flash_rate(nxt["k"], False)
    st = plus.load()
    rec2 = st["notes_srs"][nxt["k"]]
    check("مش فاكرها تفضل النهارده", rec2["due"] == plus.today() and rec2["reps"] == 0, rec2)

    # ---------- تكرار «عارفها» يباعد المواعيد
    key2 = nxt["k"]
    gaps = []
    for _ in range(4):
        plus.flash_rate(key2, True)
        gaps.append(plus.load()["notes_srs"][key2]["due"])
    check("المواعيد بتزيد", gaps[0] < gaps[1] < gaps[2] < gaps[3], gaps)
    check("اتقنتها بعد ٣ مراجعات", plus.flash_stats()["learned"] >= 1, plus.flash_stats())

    # ---------- مفيش مستحق → شاشة الخلاص
    for c in plus.flash_cards():
        if c["due"] <= plus.today():
            plus.flash_rate(c["k"], True)
    text, kb = plus.flash_text()
    check("شاشة مفيش مستحق", "مفيش بطاقات مستحقة" in text or "خلصت" in text, text[:200])
    check("فيها أقرب مراجعة", "أقرب مراجعة" in text or "خلصت" in text, text)

    # ---------- هدف الملفات الأسبوعي
    d = plus.files_week()
    check("مفيش هدف", d["goal"] == 0 and d["done"] == 0, d)
    text = plus.files_week_text()
    check("بيشرح إزاي يحدد", "/wfiles" in text, text[:150])

    ok, msg = plus.set_files_week_goal(5)
    check("الهدف اتحدد", ok and plus.load()["files_week_goal"] == 5, msg)
    ok2, msg2 = plus.set_files_week_goal(0)
    check("هدف صفر مرفوض", not ok2, msg2)
    ok3, msg3 = plus.set_files_week_goal("abc")
    check("هدف مش رقم مرفوض", not ok3, msg3)

    # ---------- نخلص ملفين النهارده
    plus.mark("fiqh", "درس 1")
    plus.mark("fiqh", "درس 2")
    d = plus.files_week()
    check("خلصت ٢", d["done"] == 2, d)
    check("فاضل ٣", d["need"] == 3, d)
    check("أيام باقية ١-٧", 1 <= d["left_days"] <= 7, d["left_days"])
    text = plus.files_week_text()
    check("النص فيه التقدم", "2" in text and "5" in text, text)
    check("النص فيه فاضل", "فاضل" in text, text)
    check("النص فيه بار", "█" in text, text)

    # ---------- ملف من أسبوع فات مش بيتحسب
    old = (plus.week_start_sat() - dt.timedelta(days=2)).isoformat()
    st = plus.load()
    st["items"]["alg::درس 1"] = {"done": old}
    plus.save(st)
    check("ملف قديم مش بيتحسب", plus.files_week()["done"] == 2, plus.files_week())

    # ---------- الأوامر والأزرار
    res = plus.handle_command("/flash")
    check("الأمر /flash بيرد", res is not None and res[0], (res or [None])[0])
    res = plus.handle_command("/wfiles")
    check("الأمر /wfiles بيرد", res is not None and res[0] and "هدف" in res[0],
          (res or [None])[0])
    res = plus.handle_command("/wfiles 9")
    check("تحديد الهدف بالأمر", plus.load()["files_week_goal"] == 9, res and res[0][:80])
    cb = plus.handle_callback("p:wfiles")
    check("زرار تحديد الهدف", cb is not None and "wfilesset" in str(cb[1]), cb and cb[0][:80])
    cb = plus.handle_callback("p:wfilesset:4")
    check("اختيار ٤ ملفات", plus.load()["files_week_goal"] == 4, cb and cb[0][:80])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات البطاقات وهدف الملفات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
