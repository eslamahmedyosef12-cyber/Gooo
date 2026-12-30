#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /planorphan + /examkitgap في البوت الخاص."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-po-")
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
    t = plus.now_local().date()

    # ---------- 1) خطتك مقابل منهجك
    txt = plus.plan_orphan_text(plus.load())
    check("من غير خطة بيقول", "/planauto" in txt, txt[:200])

    st = plus.load()
    st["plan_assigned"] = {
        "fiqh::الوضوء": "2026-12-30",
        "fiqh::الزكاة": "2026-12-30",
    }
    plus.save(st)
    rows = plus.plan_orphan_rows(plus.load())
    by = {r["sid"]: r for r in rows}
    check("الفقه فيه ملف غريب", by["fiqh"]["ghosts"] == ["الزكاة"], by.get("fiqh"))
    check("الفقه ناقصه الصلاة", by["fiqh"]["missing"] == ["الصلاة"], by.get("fiqh"))
    check("الجبر كله ناقص", by["alg"]["missing"] == ["المعادلات"], by.get("alg"))

    txt = plus.plan_orphan_text(plus.load())
    check("النص فيه الغريب", "الزكاة" in txt, txt[:400])
    check("النص فيه الناقص", "مش داخلة خطتك" in txt, txt[:500])

    # ---------- 2) الشنطة قبل الامتحانات
    txt = plus.exam_kit_gap_text(plus.load())
    check("من غير امتحانات بيقول", "/exam" in txt, txt[:160])

    st = plus.load()
    st["exams"] = {"fiqh": (t + dt.timedelta(days=1)).isoformat(),
                   "alg": (t + dt.timedelta(days=20)).isoformat()}
    st["exam_kit"] = [{"t": "كارنيه", "done": True}, {"t": "قلم", "done": False},
                      {"t": "آلة حاسبة", "done": False}]
    plus.save(st)

    rows = plus.exam_kit_gap_rows(plus.load())
    check("امتحانين", len(rows) == 2, len(rows))
    f = [r for r in rows if r["sid"] == "fiqh"][0]
    check("ناقص ٢", len(f["left"]) == 2, f)
    check("جاهز ١", f["done"] == 1, f)
    check("فاضل يوم", f["days"] == 1, f)

    txt = plus.exam_kit_gap_text(plus.load())
    check("النص فيه الفقه", "الفقه" in txt, txt[:400])
    check("النص فيه الناقص", "ناقص" in txt, txt[:400])
    check("النص فيه القلم", "قلم" in txt, txt[:500])

    # شنطة كاملة
    st = plus.load()
    st["exam_kit"] = [{"t": "كارنيه", "done": True}]
    plus.save(st)
    txt = plus.exam_kit_gap_text(plus.load())
    check("بيقول كاملة", "كاملة" in txt, txt[:400])

    res = plus.handle_command("/planorphan")
    check("أمر الخطة شغال", bool(res and res[0]), res)
    res2 = plus.handle_command("/examkitgap")
    check("أمر الشنطة شغال", bool(res2 and res2[0]), res2)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات الخطة مقابل المنهج والشنطة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
