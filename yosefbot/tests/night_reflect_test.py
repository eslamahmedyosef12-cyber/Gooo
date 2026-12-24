#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار روتين قبل النوم /night والمذكرات الأسبوعية /reflect (البوت الخاص).

    python yosefbot/tests/night_reflect_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-nr-")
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


def reset():
    st = plus.load()
    st["items"] = {}
    st["notes"] = {}
    st["notes_srs"] = {}
    st["journal"] = {}
    st["streak"] = 0
    plus.save(st)
    return plus.load()


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس %d" % i} for i in range(1, 4)]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس %d" % i} for i in range(1, 3)]},
    ])
    reset()
    t = plus.now_local().date()

    # ---------- روتين فاضي
    d = plus.night_plan()
    check("مفيش مستحق", d["due_items"] == [], d["due_items"])
    check("مفيش بطاقات", d["due_cards"] == [], d["due_cards"])
    check("فيه ملف جاي", d["next_file"] is not None, d["next_file"])
    text = plus.night_text()
    check("النص فيه العنوان", "قبل النوم" in text, text[:120])
    check("النص فيه بكره", "بكره" in text, text)

    # ---------- مستحق + بطاقات
    st = plus.load()
    st["items"][plus.key("fiqh", "درس 1")] = {
        "done": (t - dt.timedelta(days=5)).isoformat(),
        "next": (t - dt.timedelta(days=1)).isoformat()}
    st["notes"] = {plus.key("fiqh", "درس 2"): "ملاحظة أولى"}
    plus.save(st)

    d = plus.night_plan()
    check("ملف مستحق", len(d["due_items"]) == 1, d["due_items"])
    check("بطاقة مستحقة", len(d["due_cards"]) == 1, d["due_cards"])
    text = plus.night_text()
    check("النص فيه راجع", "راجع" in text, text)
    check("النص فيه البطاقة", "بطاقة" in text, text)
    check("النص فيه ٥ دقايق", "٥ دقايق" in text, text)

    # ---------- السلسلة
    st = plus.load()
    st["streak"] = 4
    plus.save(st)
    text = plus.night_text()
    check("النص فيه السلسلة", "سلسلتك" in text and "4" in text, text)

    # ---------- المذكرات
    check("مفيش مذكرات", plus.journal_rows() == [], plus.journal_rows())
    text = plus.reflect_text()
    check("النص بيشجع", "لسه ما كتبتش" in text, text[:200])
    check("النص فيه الصيغة", "/reflect" in text, text)

    ok, msg = plus.set_reflection("أ")
    check("نص قصير مرفوض", not ok, msg)
    ok, msg = plus.set_reflection("الأسبوع ده ذاكرت فقه أكتر والصعب كان الجبر")
    check("التأمل اتسجل", ok, msg)
    rows = plus.journal_rows()
    check("تأمل واحد", len(rows) == 1, rows)
    check("الأسبوع صح", rows[0]["w"] == plus.week_label(), rows[0])

    text = plus.reflect_text()
    check("النص فيه سجلت", "سجلت تأمل" in text, text)
    check("النص فيه التأمل", "الجبر" in text, text)

    # ---------- أسابيع سابقة
    st = plus.load()
    st["journal"]["2026-W01"] = "بداية الترم كانت صعبة"
    plus.save(st)
    rows = plus.journal_rows()
    check("تأملين", len(rows) == 2, rows)
    check("الأحدث الأول", rows[0]["w"] == plus.week_label(), rows[0])
    text = plus.reflect_text()
    check("النص فيه القديم", "بداية الترم" in text, text)

    # ---------- الأمر شغال
    res = plus.handle_command("/night")
    check("الأمر /night شغال", res is not None and res[0] and "قبل النوم" in res[0],
          (res or [None])[0])
    res = plus.handle_command("/reflect")
    check("الأمر /reflect شغال", res is not None and res[0] and "مذكراتك" in res[0],
          (res or [None])[0])
    res = plus.handle_command("/reflect تأمل جديد للأسبوع")
    check("تسجيل تأمل بالأمر", res is not None and res[0] and "سجلت" in res[0],
          (res or [None])[0])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات روتين الليل والمذكرات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
