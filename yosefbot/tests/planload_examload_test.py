#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: وقت خطة النهارده /planload + حمل الامتحانات /examload (البوت الخاص).

    python yosefbot/tests/planload_examload_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-pl-")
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

    # ---------- وقت خطة النهارده
    d = plus.plan_load(st)
    check("فيه ملفات", d["items"] > 0, d)
    check("مفيش ملفات مخلّصة", d["files_done"] == 0, d["files_done"])
    txt = plus.plan_load_text(st)
    check("النص بيطلب بيانات", "مش عارف أحسب وقتك" in txt, txt[:400])

    st["items"] = {
        "fiqh::درس 1": {"done": iso(-3)},
        "fiqh::درس 2": {"done": iso(-2)},
        "alg::درس 1": {"done": iso(-1)},
    }
    st["minutes_by_day"] = {iso(-3): 60, iso(-2): 30, iso(-1): 60}
    plus.save(st)
    st = plus.load()

    d = plus.plan_load(st)
    check("٣ ملفات مخلّصة", d["files_done"] == 3, d["files_done"])
    check("١٥٠ دقيقة", d["minutes"] == 150, d["minutes"])
    check("٥٠ دقيقة للملف", int(round(d["per_file"])) == 50, d["per_file"])
    check("خطة النهارده بالوقت", int(round(d["need"])) == d["items"] * 50, d["need"])

    txt = plus.plan_load_text(st)
    check("النص فيه متوسط الملف", "متوسط الملف" in txt, txt[:400])
    check("النص فيه محتاجة", "محتاجة" in txt, txt[:500])

    st["focus_goal"] = 40
    plus.save(st)
    st = plus.load()
    txt = plus.plan_load_text(st)
    check("النص فيه هدف التركيز", "هدف تركيزك" in txt, txt[:700])

    # ---------- حمل الامتحانات
    txt = plus.exam_load_text(st)
    check("من غير امتحانات", "مفيش امتحانات مسجلة" in txt, txt[:250])

    st["exams"] = {"fiqh": iso(5), "alg": iso(30)}
    plus.save(st)
    st = plus.load()

    rows = plus.exam_load(st)
    check("امتحانين", len(rows) == 2, rows)
    check("الأقرب الأول", rows[0]["sid"] == "fiqh", rows[0])
    check("فاضل ٥ أيام", rows[0]["days"] == 5, rows[0]["days"])
    check("الفقه فاضل ملفين", rows[0]["left"] == 2, rows[0]["left"])
    check("محتاج ٠.٤ في اليوم", abs(rows[0]["need"] - 0.4) < 1e-9, rows[0]["need"])

    txt = plus.exam_load_text(st)
    check("النص فيه الفقه", "الفقه" in txt, txt[:400])
    check("النص فيه فاضل ٥", "فاضل 5 يوم" in txt, txt[:400])
    check("النص فيه الإجمالي", "إجمالي الملفات الباقية" in txt, txt[:600])

    st["exams"] = {"fiqh": iso(-2)}
    plus.save(st)
    st = plus.load()
    txt = plus.exam_load_text(st)
    check("امتحان عدّى", "عدّى" in txt, txt[:300])

    # ---------- الأوامر موصولة
    for cmd in ("/planload", "/examload"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, bool(res) and bool(res[0]), (res or [""])[0][:80])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات وقت الخطة وحمل الامتحانات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
