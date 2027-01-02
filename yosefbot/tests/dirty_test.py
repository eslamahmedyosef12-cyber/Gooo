#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /dirty (بيانات قديمة) + /sleepmix (نومك على الأيام) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-dt-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}, {"t": "الصلاة"}]},
        {"k": "nahw", "n": "النحو", "items": [{"t": "المرفوعات"}]},
    ])
    t = plus.now_local().date()

    # ---------- ١) كله نضيف
    d = plus.dirty_rows(plus.load())
    check("١ مفيش ملاحظات", d["notes"] == [], d)
    check("١ مفيش درجات", d["grades"] == [], d)
    txt = plus.dirty_text(plus.load())
    check("١ نص", "كله نضيف" in txt, txt)

    # ---------- ٢) ملاحظة على ملف مش موجود + مادة مش موجودة
    st = plus.load()
    st["notes"] = {plus.key("fiqh", "ملف قديم"): "ملاحظة قديمة",
                   plus.key("old", "حاجة"): "مادة قديمة"}
    plus.save(st)
    d = plus.dirty_rows(plus.load())
    check("٢ ملاحظتين", len(d["notes"]) == 2, d)
    reasons = [r["why"] for r in d["notes"]]
    check("٢ سبب الملف", "الملف مش موجود" in reasons, d)
    check("٢ سبب المادة", "المادة مش موجودة" in reasons, d)
    txt = plus.dirty_text(plus.load())
    check("٢ نص", "بيانات قديمة" in txt, txt)
    check("٢ نص العدد", "حاجة على مواد أو ملفات مش موجودة" in txt, txt)

    # ---------- ٣) ملاحظة على ملف موجود مش محسوبة
    st = plus.load()
    st["notes"] = {plus.key("fiqh", "الوضوء"): "ملاحظة صح"}
    plus.save(st)
    check("٣ نضيف", plus.dirty_rows(plus.load())["notes"] == [],
          plus.dirty_rows(plus.load()))

    # ---------- ٤) غلطات ودرجات وأهداف على مواد قديمة
    st = plus.load()
    st["misses"] = [{"d": t.isoformat(), "sid": "old", "why": "سبب"},
                    {"d": t.isoformat(), "sid": "old", "why": "سبب تاني"},
                    {"d": t.isoformat(), "sid": "fiqh", "why": "صح"}]
    st["grades"] = {"old": [{"s": 10, "m": 20, "w": 1, "t": "x", "d": t.isoformat()}]}
    st["targets"] = {"old": 90, "fiqh": 80}
    plus.save(st)
    d = plus.dirty_rows(plus.load())
    check("٤ غلطتين", sum(r["n"] for r in d["misses"]) == 2, d)
    check("٤ مادة الغلطات", d["misses"][0]["sid"] == "old", d)
    check("٤ درجة قديمة", len(d["grades"]) == 1 and d["grades"][0]["sid"] == "old", d)
    check("٤ هدف قديم", len(d["targets"]) == 1 and d["targets"][0]["sid"] == "old", d)
    txt = plus.dirty_text(plus.load())
    check("٤ نص غلطات", "غلطات:" in txt, txt)
    check("٤ نص درجات", "درجات:" in txt, txt)
    check("٤ نص أهداف", "أهداف:" in txt, txt)

    # ---------- ٥) النوم: مفيش
    b = plus.sleep_mix_rows(60, plus.load())
    check("٥ فاضي", b["rows"] == [], b)
    txt = plus.sleep_mix_text(60, plus.load())
    check("٥ نص", "لسه ما سجلتش نومك" in txt, txt)

    # ---------- ٦) نوم على أيام مختلفة
    monday = t - dt.timedelta(days=(t.weekday() - 0) % 7)
    friday = t - dt.timedelta(days=(t.weekday() - 4) % 7)
    st = plus.load()
    st["sleep"] = {monday.isoformat(): 5.5, friday.isoformat(): 8.0}
    plus.save(st)
    b = plus.sleep_mix_rows(60, plus.load())
    check("٦ صفين", len(b["rows"]) == 2, b)
    check("٦ الأقل الأول", b["rows"][0]["avg"] == 5.5, b)
    check("٦ الاسم", b["rows"][0]["name"] == plus.WEEKDAYS_AR[0], b)
    txt = plus.sleep_mix_text(60, plus.load())
    check("٦ نص", "نومك على أيام الأسبوع" in txt, txt)
    check("٦ نص تحذير", "أقل نوم" in txt, txt)
    check("٦ نص أكتر", "أكتر نوم" in txt, txt)

    # ---------- ٧) بره النافذة
    st = plus.load()
    st["sleep"] = {(t - dt.timedelta(days=200)).isoformat(): 7}
    plus.save(st)
    check("٧ بره النافذة", plus.sleep_mix_rows(60, plus.load())["rows"] == [],
          plus.sleep_mix_rows(60, plus.load()))

    # ---------- ٨) الأوامر شغالة
    for cmd in ("/dirty", "/sleepmix"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, res is not None and isinstance(res[0], str) and res[0], res)
    res = plus.handle_command("/help")
    h = res[0] if res else ""
    for cmd in ("/dirty", "/sleepmix"):
        check("الدليل فيه %s" % cmd, cmd in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
