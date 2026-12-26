#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: خلاصة من آخر جلسة /learned + كارت ملف /filecard (البوت الخاص).

    python yosefbot/tests/learned_filecard_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-lf-")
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

    # ---------- learned
    ok, msg = plus.learned_from_session("   ", st=plus.load())
    check("فاضي مرفوض", ok is False and "/learned" in msg, msg)
    ok, msg = plus.learned_from_session("خلاصة", st=plus.load())
    check("مفيش جلسات", ok is False and "مفيش جلسات" in msg, msg)

    plus.log_minutes("20", "fiqh::الوضوء", st=plus.load())
    ok, msg = plus.learned_from_session("فهمت شروط الوضوء", st=plus.load())
    st = plus.load()
    check("الخلاصة اتضافت", ok is True, msg)
    note = str((st.get("notes") or {}).get(plus.key("fiqh", "الوضوء")) or "")
    check("النص في الملاحظة", "فهمت شروط الوضوء" in note, note)
    check("اتسجلت في المراجعة",
          plus.key("fiqh", "الوضوء") in (st.get("notes_reviewed") or {}),
          st.get("notes_reviewed"))

    ok, msg = plus.learned_from_session("وحاجة تانية كمان", st=plus.load())
    st = plus.load()
    note = str((st.get("notes") or {}).get(plus.key("fiqh", "الوضوء")) or "")
    check("بتتضاف مش بتستبدل", "فهمت شروط الوضوء" in note and "وحاجة تانية" in note, note)

    # جلسة مش مربوطة بملف
    plus.log_minutes("10", st=plus.load())
    ok, msg = plus.learned_from_session("خلاصة", st=plus.load())
    check("جلسة من غير ملف", ok is False and "مش مربوطة" in msg, msg)

    # ---------- filecard
    txt = plus.file_card_text("fiqh", st=plus.load())
    check("صيغة غلط", "/filecard" in txt, txt[:150])
    txt = plus.file_card_text("xyz::الوضوء", st=plus.load())
    check("مادة مش موجودة", "مش موجودة" in txt, txt[:150])
    txt = plus.file_card_text("fiqh::حاجة", st=plus.load())
    check("ملف مش موجود", "مفيش ملف" in txt, txt[:150])

    txt = plus.file_card_text("fiqh::الوضوء", st=plus.load())
    check("فيه الاسم", "الوضوء" in txt, txt[:200])
    check("فيه الحالة", "الحالة" in txt, txt[:300])
    check("فيه لسه", "لسه" in txt, txt[:300])
    check("فيه الملاحظة", "فهمت شروط الوضوء" in txt, txt[:600])
    check("فيه الأمر", "/focusnext" in txt, txt[:700])

    plus.mark("fiqh", "الوضوء")
    st = plus.load()
    st["items"][plus.key("fiqh", "الوضوء")]["hard"] = True
    st["misses"] = [
        {"d": plus.today(), "sid": "fiqh", "f": "الوضوء", "why": "نسيان"},
        {"d": plus.today(), "sid": "fiqh", "f": "الوضوء", "why": "نسيان"},
    ]
    plus.save(st)
    txt = plus.file_card_text("fiqh::الوضوء", st=plus.load())
    check("فيه خلصته", "خلصته" in txt, txt[:300])
    check("فيه صعب", "صعب" in txt, txt[:400])
    check("فيه الأخطاء", "غلطت فيه" in txt and "2" in txt, txt[:600])
    check("فيه أكتر سبب", "نسيان" in txt, txt[:700])
    check("فيه المراجعة", "/review" in txt, txt[:800])

    # ---------- الأوامر موصولة
    res = plus.handle_command("/learned خلاصة تانية")
    check("أمر /learned شغال", bool(res) and bool(res[0]), (res or [""])[0][:80])
    res = plus.handle_command("/learned")
    check("أمر /learned من غير وسائط", bool(res) and "/learned" in res[0],
          (res or [""])[0][:120])
    res = plus.handle_command("/filecard fiqh::الصلاة")
    check("أمر /filecard شغال", bool(res) and bool(res[0]), (res or [""])[0][:80])
    res = plus.handle_command("/filecard")
    check("أمر /filecard من غير وسائط", bool(res) and "/filecard" in res[0],
          (res or [""])[0][:120])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الخلاصة وكارت الملف ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
