#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examweekplan (خطة أسبوع الامتحانات) + /mbslip (كراسة الأخطاء) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-ewm-")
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

    # ---------- ١) خطة الأسبوع: فاضية
    txt = plus.exam_week_plan_text(7, plus.load())
    check("أسبوع: فيه العنوان", "خطة أسبوع الامتحانات" in txt, txt[:200])
    check("أسبوع: مفيش امتحانات لكن فيه خطة", "كمّل خطتك" in txt, txt[:400])

    # ---------- ٢) خطة الأسبوع: امتحان بعد يومين
    st = plus.load()
    st["exams"] = {"fiqh": (today + dt.timedelta(days=2)).isoformat()}
    plus.save(st)
    txt = plus.exam_week_plan_text(7, plus.load())
    check("أسبوع: فيه النهارده", "النهارده" in txt, txt[:400])
    check("أسبوع: فيه بكرة", "بكرة" in txt, txt[:600])
    check("أسبوع: فيه الامتحان", "⚠️ امتحان الفقه" in txt, txt[:700])
    check("أسبوع: فيه ورقة المراجعة", "/examrevsheet fiqh" in txt, txt[:700])
    check("أسبوع: فيه مراجعة المادة", "مراجعة الفقه" in txt, txt[:400])
    check("أسبوع: فيه خطة المادة", "/examplan fiqh" in txt, txt[:500])
    check("أسبوع: ٧ أيام", txt.count("<b>") >= 7, txt.count("<b>"))

    # ---------- ٣) خطة الأسبوع: امتحان بعيد بره النافذة
    st = plus.load()
    st["exams"] = {"nahw": (today + dt.timedelta(days=20)).isoformat()}
    plus.save(st)
    txt = plus.exam_week_plan_text(7, plus.load())
    check("أسبوع: الامتحان البعيد مش ظاهر", "⚠️ امتحان" not in txt, txt[:600])

    # ---------- ٤) كراسة الأخطاء: فاضية
    txt = plus.mb_slip_text(plus.load())
    check("كراسة: فيه العنوان", "كراسة أخطائي" in txt, txt[:200])
    check("كراسة: فاضية", "مفيش غلطات مسجلة" in txt, txt[:300])

    # ---------- ٥) كراسة الأخطاء: بيانات
    st = plus.load()
    st["mistake_bank"] = [
        {"d": today.isoformat(), "sid": "fiqh", "what": "نسيت شرط الوضوء",
         "why": "استعجال", "fixed": "", "note": ""},
        {"d": today.isoformat(), "sid": "nahw", "what": "خلطت الفاعل بالمفعول",
         "why": "", "fixed": "", "note": ""},
    ]
    plus.save(st)
    rows = plus.mistake_bank_rows(plus.load(), open_only=True)
    check("٢ غلطات مفتوحة", len(rows) == 2, rows)
    ok, msg = plus.fix_mistake_item(2, plus.load())
    check("الغلطة التانية اتصلحت", ok is True, msg)
    st = plus.load()
    st["mistake_bank"][0]["note"] = "راجع الشرط الأول"
    plus.save(st)
    txt = plus.mb_slip_text(plus.load())
    check("كراسة: فيه الفقه", "الفقه" in txt, txt[:500])
    check("كراسة: فيه النحو", "النحو" in txt, txt[:600])
    check("كراسة: فيه الغلطة", "نسيت شرط الوضوء" in txt, txt[:500])
    check("كراسة: فيه الملاحظة", "ملاحظة: راجع الشرط الأول" in txt, txt[:700])
    check("كراسة: علامة المفتوح", "[ ]" in txt, txt[:700])
    check("كراسة: علامة المتصلح", "[x]" in txt, txt[:800])
    check("كراسة: العدد", "مفتوحة: 1 · اتصلحت: 1" in txt, txt[:400])

    # ---------- ٦) الأوامر والماركرات
    names = [c for _, rows in plus.HELP_GROUPS for c, _ in rows]
    check("/examweekplan في الدليل", "/examweekplan" in names, names[-6:])
    check("/mbslip في الدليل", "/mbslip" in names, names[-6:])
    bot_src = (HERE / "bot.py").read_text(encoding="utf-8")
    check("ماركر mbslip", 'doc == "mbslip"' in bot_src, "")
    check("bot بيستخدم mb_slip_text", "plus.mb_slip_text()" in bot_src, "")

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
