#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examkitfile (شنطة الامتحان كملف) + /planslip (خطة الأسبوع كملف) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-kps-")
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
    today = plus.now_local().date()

    # ---------- ١) الشنطة: العناصر الافتراضية
    txt = plus.kit_slip_text(plus.load())
    check("شنطة: فيه العنوان", "شنطة الامتحان" in txt, txt[:200])
    check("شنطة: فيه جاهز من عدد", "جاهز: 0 من" in txt, txt[:400])
    check("شنطة: فيه مربعات", "[ ]" in txt, txt[:500])

    # ---------- ٢) الشنطة: عناصر
    ok, msg = plus.kit_add("قلم", plus.load())
    check("شنطة: قلم اتضاف", ok is True, msg)
    ok, msg = plus.kit_add("مسطرة", plus.load())
    check("شنطة: مسطرة اتضافت", ok is True, msg)
    items = plus.kit_items(plus.load())
    check("شنطة: ٢ عناصر", len(items) >= 2, items)
    plus.kit_done(1, plus.load())
    txt = plus.kit_slip_text(plus.load())
    check("شنطة: فيه القلم", "قلم" in txt, txt[:400])
    check("شنطة: فيه المسطرة", "مسطرة" in txt, txt[:400])
    check("شنطة: علامة الجاهز", "[x]" in txt, txt[:400])
    check("شنطة: علامة الناقص", "[ ]" in txt, txt[:400])
    check("شنطة: عدد الجاهز", "جاهز: 1 من" in txt, txt[:400])

    # ---------- ٣) الشنطة: أقرب امتحان
    st = plus.load()
    st["exams"] = {"fiqh": (today + dt.timedelta(days=2)).isoformat()}
    plus.save(st)
    txt = plus.kit_slip_text(plus.load())
    check("شنطة: فيه الامتحان", "أقرب امتحان" in txt, txt[:400])
    check("شنطة: فاضل يومين", "فاضل 2 يوم" in txt, txt[:400])

    # ---------- ٤) خطة الأسبوع: مفيش بيانات
    txt = plus.plan_slip_text(plus.load())
    check("خطة: فيه العنوان", "خطة الأسبوع" in txt, txt[:200])
    check("خطة: فيه التاريخ", today.isoformat() in txt, txt[:200])
    check("خطة: قسم الملفات", "ملفات الخطة:" in txt, txt[:300])
    check("خطة: قسم الامتحانات", "الامتحانات الجاية:" in txt, txt[:400])
    check("خطة: قسم المواضيع", "مواضيع محتاجة مراجعة:" in txt, txt[:500])

    # ---------- ٥) خطة الأسبوع: بيانات
    plus.add_topic("fiqh", "الصلاة", 1, st=plus.load())
    st = plus.load()
    st["notes_srs"] = {plus.key("fiqh", "الوضوء"): {"due": today.isoformat(), "reps": 1}}
    st["items"] = {plus.key("nahw", "المرفوعات"): {"done": "", "reviews": 0,
                                                  "next": "", "saved": False, "hard": True}}
    plus.save(st)
    txt = plus.plan_slip_text(plus.load())
    check("خطة: فيه الامتحان", "الفقه" in txt, txt[:600])
    check("خطة: فيه الموضوع الضعيف", "الصلاة" in txt, txt[:700])
    check("خطة: فيه البطاقات", "بطاقات مستحقة: 1" in txt, txt[:800])
    check("خطة: فيه الصعب", "ملفات متعلّمة صعب: 1" in txt, txt[:800])
    check("خطة: فيه مربع التعلم", "[ ]" in txt, txt[:600])

    # ---------- ٦) الأوامر والماركرات
    names = [c for _, rows in plus.HELP_GROUPS for c, _ in rows]
    check("/examkitfile في الدليل", "/examkitfile" in names, names[-6:])
    check("/planslip في الدليل", "/planslip" in names, names[-6:])
    bot_src = (HERE / "bot.py").read_text(encoding="utf-8")
    check("ماركر examkitfile", 'doc == "examkitfile"' in bot_src, "")
    check("ماركر planslip", 'doc == "planslip"' in bot_src, "")
    check("bot بيستخدم kit_slip_text", "plus.kit_slip_text()" in bot_src, "")
    check("bot بيستخدم plan_slip_text", "plus.plan_slip_text()" in bot_src, "")

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
