#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /findall (بحث شامل) و /confnote (سبب ضعف الثقة)."""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-fa-")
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
    ])

    t = plus.findall_text("ك")
    check("بحث قصير بيشرح", "كلمتين على الأقل" in t, t[:200])
    t = plus.findall_text("زززز")
    check("مفيش نتيجة", "مفيش حاجة فيها الكلمة" in t, t[:200])

    t = plus.findall_text("الوضوء")
    check("فيه الملف", "ملف" in t and "الوضوء" in t, t[:400])

    plus.add_note("fiqh", "الوضوء", "الوضوء فيه سنن مهمة")
    t = plus.findall_text("سنن")
    check("فيه الملاحظة", "ملاحظة" in t, t[:400])

    plus.add_miss("fiqh", "نسيان", "الصلاة")
    t = plus.findall_text("الصلاة")
    check("فيه الغلطة أو الملف", "غلطة" in t or "ملف" in t, t[:500])

    plus.doubt_add("fiqh", "إزاي أرتب الوضوء والصلاة")
    t = plus.findall_text("أرتب")
    check("فيه السؤال", "سؤال" in t, t[:500])

    plus.tnote_add("fiqh", "ركز على سنن الوضوء")
    t = plus.findall_text("سنن")
    check("فيه كلام المدرس", "كلام مدرس" in t, t[:600])

    plus.book_add("fiqh", "الفقه الميسر", 120)
    t = plus.findall_text("الميسر")
    check("فيه الكتاب", "كتاب" in t, t[:600])

    res = plus.handle_command("/findall الوضوء")
    check("الأمر شغال", res and "بحث في كل حاجة" in res[0], (res or [""])[0][:200])

    t = plus.conf_notes_text()
    check("مفيش أسباب", "لسه ما كتبتش أسباب" in t, t[:200])

    ok, msg = plus.set_conf_note("fiqh", "مش فاهم باب البيوع")
    check("اتسجل السبب", ok and "الفقه" in msg, msg)
    ok2, msg2 = plus.set_conf_note("xxx", "سبب")
    check("مادة غلط", not ok2, msg2)
    ok3, msg3 = plus.set_conf_note("fiqh", "ا")
    check("سبب قصير", not ok3, msg3)

    t = plus.conf_notes_text()
    check("السبب ظاهر", "باب البيوع" in t, t[:400])

    plus.set_subject_conf("fiqh", 2)
    t = plus.conf_notes_text()
    check("فيه الثقة", "ثقة 2/5" in t, t[:400])

    res = plus.handle_command("/confnote fiqh -")
    check("اتمسح", res and "اتمسح" in res[0], (res or [""])[0][:200])
    st = plus.load()
    check("مش موجود", "fiqh" not in (st.get("conf_notes") or {}), st.get("conf_notes"))

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات البحث والسبب ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
