#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار سجل الجلسات والملفات الصعبة (البوت الخاص).

    python yosefbot/tests/sessions_hard_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-sh-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس ١"}, {"t": "درس ٢"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس ١"}]},
    ])

    # ---------------- سجل الجلسات
    check("السجل فاضي في الأول", plus.session_log() == [], plus.session_log())
    txt, kb = plus.sessions_text()
    check("شاشة فاضية بتقول مفيش جلسات", "مفيش جلسات" in txt, txt[:120])
    keys = [b["callback_data"] for row in kb["inline_keyboard"] for b in row]
    check("زرار بدء جلسة", "p:focus" in keys, keys)

    plus.focus_start(25)
    minutes = plus.focus_finish()
    check("الجلسة خلصت 25 دقيقة", minutes == 25, minutes)
    log = plus.session_log()
    check("الجلسة اتسجلت", len(log) == 1, log)
    check("الجلسة فيها الدقايق", int(log[0]["min"]) == 25, log)
    check("الجلسة فيها وقت", len(str(log[0]["ts"])) >= 16, log)
    check("جلسة النهارده متسجلة", len(plus.sessions_today()) == 1, plus.sessions_today())

    plus.focus_start(45)
    plus.focus_finish()
    log = plus.session_log()
    check("جلسة تانية اتسجلت", len(log) == 2, log)
    check("الأحدث الأول", int(log[0]["min"]) == 45, log)

    txt, kb = plus.sessions_text()
    check("النص فيه عدد جلسات النهارده", "2 جلسة" in txt, txt[:200])
    check("النص فيه الإجمالي", "70 دقيقة" in txt, txt[:300])
    check("النص فيه آخر الجلسات", "آخر الجلسات" in txt, txt[:400])
    check("النص فيه المتوسط", "المتوسط" in txt, txt[-200:])

    # جلسة ملغية مش بتتسجل
    plus.focus_start(15)
    plus.focus_cancel()
    check("الجلسة الملغية مش بتتسجل", len(plus.session_log()) == 2, plus.session_log())

    # السجل محدود الحجم
    st = plus.load()
    st["sessions_log"] = [{"ts": "2026-01-01T10:00", "min": 5}] * 400
    plus.save(st)
    plus.focus_start(10)
    plus.focus_finish()
    check("السجل محدود بـ300", len(plus.load()["sessions_log"]) <= plus.SESSION_MAX,
          len(plus.load()["sessions_log"]))

    # ---------------- الملفات الصعبة
    check("مفيش صعب في الأول", plus.hard_items() == [], plus.hard_items())
    txt, kb = plus.hard_text()
    check("شاشة فاضية للصعب", "مفيش ملفات معلّمة صعبة" in txt, txt[:120])

    check("تعليم ملف صعب", plus.toggle_hard("fiqh", "درس ١") is True)
    check("الملف ظهر في القائمة", len(plus.hard_items()) == 1, plus.hard_items())
    check("is_hard بيقول آه", plus.is_hard("fiqh", "درس ١") is True)
    check("ملف تاني مش صعب", plus.is_hard("alg", "درس ١") is False)

    plus.toggle_hard("alg", "درس ١")
    check("اتنين صعبين", len(plus.hard_items()) == 2, plus.hard_items())

    txt, kb = plus.hard_text()
    check("النص فيه العدد", "2" in txt and "الملفات الصعبة" in txt, txt[:200])
    keys = [b["callback_data"] for row in kb["inline_keyboard"] for b in row]
    check("زرار يفتح الملف", any(k.startswith("p:item:") for k in keys), keys)

    # الصعب بيرجع في المراجعة الأول
    plus.mark("fiqh", "درس ١")
    plus.mark("alg", "درس ١")
    st = plus.load()
    for sid, title in (("fiqh", "درس ١"), ("alg", "درس ١")):
        rec = st["items"][plus.key(sid, title)]
        rec["next"] = "2026-01-01"
    st["items"][plus.key("fiqh", "درس ١")]["hard"] = False
    plus.save(st)
    due = plus.review_items(5)
    check("الصعب الأول في المراجعة", due and due[0][2] == "درس ١" and due[0][0] == "alg", due[:2])

    check("شيل علامة الصعب", plus.toggle_hard("alg", "درس ١") is False)
    check("بعد الشيل مفيش صعب", plus.hard_items() == [], plus.hard_items())

    # ---------------- الواجهة
    txt, kb, doc = plus.handle_callback("p:sessions")
    check("زر سجل الجلسات شغال", "سجل الجلسات" in txt, txt[:60])
    txt, kb, doc = plus.handle_callback("p:hard")
    check("زر الملفات الصعبة شغال", "الملفات الصعبة" in txt, txt[:60])
    txt, kb, doc = plus.handle_command("/sessions")
    check("أمر /sessions شغال", "سجل الجلسات" in txt, txt[:60])
    txt, kb, doc = plus.handle_command("/hard")
    check("أمر /hard شغال", "الملفات الصعبة" in txt, txt[:60])

    # زرار صعب تحت الملف
    item = plus.find_item("fiqh", 0)
    rows = plus.item_rows("fiqh", 0, item)
    flat = [b["callback_data"] for row in rows for b in row]
    check("زرار صعب تحت الملف", "p:hard:fiqh:0" in flat, flat)
    txt, kb, doc = plus.handle_callback("p:hard:fiqh:0")
    check("الضغط على الزرار بيعلم الصعب", plus.is_hard("fiqh", "درس ١") is True, plus.hard_items())
    check("بيرجّع تأكيد التعليم", "صعب" in txt, txt[:80])

    keys = [b["callback_data"] for row in plus.menu_rows() for b in row]
    check("زرار السجل في المنيو", "p:sessions" in keys, keys[-6:])
    check("زرار الصعب في المنيو", "p:hard" in keys, keys[-6:])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات سجل الجلسات والملفات الصعبة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
