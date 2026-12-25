#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: حمل المراجعة /reviewload + بنك الغلطات /mb (البوت الخاص).

    python yosefbot/tests/reviewload_mb_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-rl-")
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

    # ---------- حمل المراجعة
    check("من غير ملاحظات", "مفيش ملاحظات" in plus.review_load_text(st),
          plus.review_load_text(st)[:200])

    st["notes"] = {
        "fiqh::درس 1": "الوضوء: الترتيب فرض",
        "fiqh::درس 2": "الصلاة: الأركان",
        "alg::درس 1": "المعادلة من الدرجة الأولى",
        "alg::درس 2": "التعويض",
        "fiqh::درس 3": "شروط الصلاة",
        "alg::درس 3": "قانون الجمع",
    }
    st["notes_srs"] = {
        "fiqh::درس 1": {"due": iso(-3), "reps": 1, "last": iso(-5)},
        "fiqh::درس 2": {"due": iso(0), "reps": 2, "last": iso(-3)},
        "alg::درس 1": {"due": iso(2), "reps": 1, "last": iso(-1)},
        "alg::درس 2": {"due": iso(2), "reps": 0, "last": ""},
        "fiqh::درس 3": {"due": iso(2), "reps": 3, "last": iso(-2)},
        "alg::درس 3": {"due": iso(5), "reps": 1, "last": iso(-1)},
    }
    plus.save(st)
    st = plus.load()

    d = plus.review_load(7, st)
    check("٧ صفوف", len(d["rows"]) == 7, len(d["rows"]))
    check("٦ بطاقات", d["total"] == 6, d["total"])
    check("متأخر واحد", d["overdue"] == 1, d["overdue"])
    check("النهارده ٢ (متأخر + مستحق)", d["rows"][0]["n"] == 2, d["rows"][0])
    check("بعد يومين ٣", d["rows"][2]["n"] == 3, d["rows"][2])
    check("بعد ٥ أيام ١", d["rows"][5]["n"] == 1, d["rows"][5])
    check("الأسبوع ٦", d["week"] == 6, d["week"])
    check("يوم فاضي صفر", d["rows"][1]["n"] == 0, d["rows"][1])

    txt = plus.review_load_text(st)
    check("النص فيه العدد", "6" in txt, txt[:300])
    check("النص فيه النهارده", "النهارده" in txt, txt[:400])
    check("النص فيه المتأخر", "متأخر" in txt, txt[:300])

    # ---------- بنك الغلطات
    ok, msg = plus.add_mistake_item("xxx", "حاجة", st=st)
    check("مادة مش موجودة مرفوضة", ok is False and "مش موجودة" in msg, msg)
    ok, msg = plus.add_mistake_item("fiqh", "", st=st)
    check("من غير نص مرفوض", ok is False, msg)

    ok, msg = plus.add_mistake_item("fiqh", "نسيت ترتيب خطوات الوضوء", st=st)
    check("تسجيل غلطة", ok is True and "الفقه" in msg, msg)
    st = plus.load()
    plus.add_mistake_item("alg", "خلطت بين قانونين", st=st)
    st = plus.load()
    rows = plus.mistake_bank_rows(st)
    check("٢ غلطات مفتوحة", len(rows) == 2, rows)
    check("الترقيم يبدأ من ١", rows[0]["n"] == 1 and rows[1]["n"] == 2, rows)
    check("الأقدم الأول", rows[0]["sid"] == "fiqh", rows[0])
    check("اسم المادة ظاهر", rows[0]["name"] == "الفقه", rows[0])

    txt = plus.mistake_bank_text(st)
    check("النص فيه مفتوح", "مفتوح" in txt, txt[:300])
    check("النص فيه الغلطة", "الوضوء" in txt, txt[:400])
    check("النص فيه أمر الإصلاح", "/mbfix 1" in txt, txt[:500])

    ok, msg = plus.fix_mistake_item("1", st=st)
    check("إصلاح رقم ١", ok is True and "صلحت" in msg, msg)
    st = plus.load()
    rows = plus.mistake_bank_rows(st)
    check("فاضل غلطة واحدة", len(rows) == 1, rows)
    check("اللي فضل هو الجبر", rows[0]["sid"] == "alg", rows[0])

    ok, msg = plus.fix_mistake_item("9", st=st)
    check("رقم بره القائمة مرفوض", ok is False, msg)
    ok, msg = plus.fix_mistake_item("abc", st=st)
    check("رقم مش رقم مرفوض", ok is False, msg)

    st = plus.load()
    txt = plus.mistake_bank_text(st)
    check("صلحت آخر ٧ أيام = ١", "صلحت آخر ٧ أيام" in txt and "1" in txt, txt[:300])

    ok, msg = plus.fix_mistake_item("1", st=st)
    st = plus.load()
    txt = plus.mistake_bank_text(st)
    check("مفيش غلطات مفتوحة", "مفيش غلطات مفتوحة" in txt, txt[:300])
    check("صلحت ٢", "2" in txt, txt[:300])

    # ---------- الأوامر موصولة
    plus.save(st)
    res = plus.handle_command("/mb fiqh غلطة جديدة")
    check("أمر /mb شغال", res and "سجلت" in res[0], (res or [""])[0][:120])
    res = plus.handle_command("/mb")
    check("عرض البنك شغال", res and "بنك غلطاتك" in res[0], (res or [""])[0][:120])
    res = plus.handle_command("/mbfix 1")
    check("أمر /mbfix شغال", res and "صلحت" in res[0], (res or [""])[0][:120])
    res = plus.handle_command("/reviewload")
    check("أمر /reviewload شغال", res and "حمل المراجعة" in res[0], (res or [""])[0][:120])
    res = plus.handle_command("/mb fiqh")
    check("أمر ناقص بيشرح", res and "/mbfix" in res[0], (res or [""])[0][:160])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات حمل المراجعة وبنك الغلطات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
