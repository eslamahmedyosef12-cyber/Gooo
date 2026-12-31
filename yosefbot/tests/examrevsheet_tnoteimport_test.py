#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examrevsheet (ورقة مراجعة مادة) + /tnoteimport (كلام المدرس دفعة) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-ers-")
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
        {"k": "fiqh", "n": "الفقه",
         "items": [{"t": "الوضوء"}, {"t": "الصلاة"}, {"t": "الزكاة"}, {"t": "الحج"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}]},
    ])
    t = plus.now_local().date()

    # ---------- ١) مادة غلط
    txt = plus.exam_rev_sheet_text("xxx", plus.load())
    check("مادة غلط مرفوضة", "examrevsheet" in txt, txt[:200])

    # ---------- ٢) ورقة من غير بيانات
    txt = plus.exam_rev_sheet_text("fiqh", plus.load())
    check("الورقة فيها العنوان", "ورقة مراجعة" in txt, txt[:200])
    check("الورقة فيها الفقه", "الفقه" in txt, txt[:200])
    check("الورقة بتقول مفيش موعد", "مفيش موعد امتحان" in txt, txt[:400])
    check("الورقة فيها كل الملفات", "4" in txt, txt[:500])

    # ---------- ٣) بيانات كاملة
    st = plus.load()
    st["exams"] = {"fiqh": (t + dt.timedelta(days=3)).isoformat()}
    st["items"] = {"fiqh::الوضوء": {"done": t.isoformat()},
                   "fiqh::الصلاة": {"hard": True}}
    st["misses"] = [{"d": t.isoformat(), "sid": "fiqh", "why": "غفلة"},
                    {"d": t.isoformat(), "sid": "fiqh", "why": "غفلة"},
                    {"d": t.isoformat(), "sid": "fiqh", "why": "نسيان"}]
    st["mistake_bank"] = [{"d": t.isoformat(), "sid": "fiqh", "what": "نسيت التشهد",
                           "why": "نسيان", "fixed": ""}]
    st["teacher_notes"] = [{"d": t.isoformat(), "sid": "fiqh", "t": "ركز على أحكام السهو"}]
    st["doubts"] = [{"d": t.isoformat(), "sid": "fiqh", "q": "إزاي أحسب نصيب الأم؟",
                     "done": ""}]
    st["notes"] = {"fiqh::الصلاة": "راجع الأركان"}
    plus.save(st)

    txt = plus.exam_rev_sheet_text("fiqh", plus.load())
    check("الورقة فيها الموعد", (t + dt.timedelta(days=3)).isoformat() in txt, txt[:300])
    check("الورقة فيها فاضل ٣ أيام", "فاضل 3 يوم" in txt, txt[:300])
    check("الملفات الفاضلة ٣", "ملفات لسه ما خلصتش (3)" in txt, txt[:500])
    check("الملف المخلص مش موجود", "الوضوء" not in txt, txt[:600])
    check("الصعب متعلّم", "🔥" in txt and "الصلاة" in txt, txt[:600])
    check("بنك الغلطات", "بنك الغلطات" in txt and "نسيت التشهد" in txt, txt[:900])
    check("أسباب الأخطاء", "غفلة 2" in txt, txt[:900])
    check("كلام المدرس", "أحكام السهو" in txt, txt[:1000])
    check("الأسئلة", "نصيب الأم" in txt, txt[:1000])
    check("ملاحظاتك", "راجع الأركان" in txt, txt[:1200])

    # ---------- ٤) كلام المدرس دفعة واحدة
    ok, msg = plus.tnote_import("fiqh", "", plus.load())
    check("نص فاضي مرفوض", ok is False, msg)
    ok, msg = plus.tnote_import("xxx", "نص", plus.load())
    check("مادة غلط مرفوضة", ok is False, msg)
    ok, msg = plus.tnote_import("alg", "راجع الدوال | حل مسائل أكتر | امتحان قريب",
                                plus.load())
    check("الاستيراد نجح", ok is True, msg)
    check("الرسالة فيها ٣", "<b>3</b>" in msg, msg)
    st = plus.load()
    alg_notes = [r["t"] for r in st["teacher_notes"] if r["sid"] == "alg"]
    check("٣ ملاحظات للجبر", len(alg_notes) == 3, alg_notes)
    check("الملاحظة القديمة ما اتلمستش",
          any(r["t"] == "ركز على أحكام السهو" for r in st["teacher_notes"]), st["teacher_notes"])

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
