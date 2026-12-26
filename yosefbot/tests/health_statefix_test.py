#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: فحص الحالة /health + تنضيف المفاتيح /statefix (البوت الخاص).

    python yosefbot/tests/health_statefix_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-hs-")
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
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}]},
    ])

    # ---------- health على حالة فاضية
    h = plus.health_stats()
    check("مفيش ملفات", h["items"] == 0, h)
    txt = plus.health_text()
    check("النص بيقول ابدأ", "/add" in txt, txt[:400])
    check("النص فيه الملفات", "ملفات" in txt, txt[:300])

    # ---------- بعد بيانات
    plus.mark("fiqh", "الوضوء")
    plus.add_note("fiqh", "الصلاة", "ملاحظة")
    plus.add_grade("fiqh", "18/20", st=plus.load())
    plus.add_exam_result("alg", "9", "10", st=plus.load())
    plus.add_mistake_item("fiqh", "غلطة", st=plus.load())
    plus.set_target("alg", "85", st=plus.load())
    plus.plan_move("fiqh::الصلاة", plus.today(), st=plus.load())
    st = plus.load()
    st["sessions_log"] = [{"ts": "2026-12-26 10:00:00", "min": 25}]
    st["minutes"] = 25
    plus.save(st)

    h = plus.health_stats()
    check("ملف متلمس واحد", h["items"] == 1, h)
    check("واحد خلص", h["done"] == 1, h)
    check("ملاحظة واحدة", h["notes"] == 1, h)
    check("درجة واحدة", h["grades"] == 1, h)
    check("نتيجة واحدة", h["results"] == 1, h)
    check("غلطة واحدة", h["bank"] == 1 and h["bank_open"] == 1, h)
    check("هدف واحد", h["targets"] == 1, h)
    check("الخطة ملف واحد", h["plan"] == 1, h)
    check("جلسة واحدة", h["sessions"] == 1 and h["minutes"] == 25, h)

    # ---------- statefix
    st = plus.load()
    st["items"][plus.key("fiqh", "ملف قديم")] = {"done": "2026-01-01"}
    st["notes"][plus.key("fiqh", "ملف قديم")] = "ملاحظة قديمة"
    st["plan_assigned"][plus.key("alg", "ملف مش موجود")] = "2026-12-01"
    plus.save(st)

    total, removed = plus.state_fix(plus.load())
    st = plus.load()
    check("اتشال ٣ مفاتيح", total == 3, (total, removed))
    check("الملف القديم راح", plus.key("fiqh", "ملف قديم") not in st["items"], st["items"])
    check("الملاحظة القديمة راحت",
          plus.key("fiqh", "ملف قديم") not in (st.get("notes") or {}), st.get("notes"))
    check("خطة الملف المش موجود راحت",
          plus.key("alg", "ملف مش موجود") not in st["plan_assigned"], st["plan_assigned"])
    check("المفاتيح الصح لسه", plus.key("fiqh", "الصلاة") in (st.get("notes") or {}),
          st.get("notes"))
    check("ملفات المادة لسه", plus.key("fiqh", "الوضوء") in st["items"], st["items"])

    txt = plus.state_fix_text(plus.load())
    check("تاني مرة مفيش حاجة", "مفيش مفاتيح قديمة" in txt, txt[:200])

    # ---------- الأوامر موصولة
    res = plus.handle_command("/health")
    check("أمر /health شغال", bool(res) and bool(res[0]), (res or [""])[0][:80])
    res = plus.handle_command("/statefix")
    check("أمر /statefix شغال", bool(res) and bool(res[0]), (res or [""])[0][:80])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات فحص الحالة والتنضيف ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
