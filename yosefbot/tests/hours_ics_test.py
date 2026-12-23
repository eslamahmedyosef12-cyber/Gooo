#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار خطة اليوم بالساعات وتصدير التقويم ICS (البوت الخاص).

    python yosefbot/tests/hours_ics_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-hi-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس ١"}, {"t": "درس ٢"}, {"t": "درس ٣"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس ١"}, {"t": "درس ٢"}]},
    ])

    # ---------------- خطة اليوم بالساعات
    check("متوسط افتراضي 25", plus.avg_session_minutes() == 25, plus.avg_session_minutes())

    blocks = plus.day_plan_blocks()
    check("فيه بلوكات للنهارده", len(blocks) == 3, len(blocks))
    first = blocks[0]
    check("البلوك الأول 25 دقيقة", int((first[1] - first[0]).total_seconds() / 60) == 25, first)
    check("بين البلوكات راحة 5 دقايق",
          int((blocks[1][0] - blocks[0][1]).total_seconds() / 60) == 5, blocks[:2])
    check("البلوك فيه مادة وملف", first[2] in ("fiqh", "alg") and first[3], first)
    check("البلوكات ورا بعض بترتيب", blocks[0][0] < blocks[1][0] < blocks[2][0])

    txt, kb = plus.day_hours_text()
    keys = [b["callback_data"] for row in kb["inline_keyboard"] for b in row]
    check("العنوان موجود", "خطة اليوم بالساعات" in txt, txt[:60])
    check("النص فيه ساعات", "🕐" in txt and ":" in txt, txt[:200])
    check("النص فيه ميعاد الخلاص", "تخلص حوالي" in txt, txt[:400])
    check("زرار تركيز بالدقايق", "p:focus:start:25" in keys, keys)

    # متوسط الجلسات الحقيقي بيغيّر البلوك
    st = plus.load()
    st["minutes"] = 300
    st["focus_sessions"] = 10
    plus.save(st)
    check("المتوسط بقى 30", plus.avg_session_minutes() == 30, plus.avg_session_minutes())
    blocks = plus.day_plan_blocks()
    check("البلوك بقى 30 دقيقة", int((blocks[0][1] - blocks[0][0]).total_seconds() / 60) == 30, blocks[0])

    st = plus.load()
    st["minutes"] = 1000
    st["focus_sessions"] = 5
    plus.save(st)
    check("المتوسط محدود بـ 60", plus.avg_session_minutes() == 60, plus.avg_session_minutes())

    # خلص كل حاجة → مفيش بلوكات
    for sid in ("fiqh", "alg"):
        for item in plus.section(sid)["items"]:
            plus.mark(sid, item["t"])
    check("مفيش بلوكات بعد الخلاص", plus.day_plan_blocks() == [], plus.day_plan_blocks())
    txt, kb = plus.day_hours_text()
    check("رسالة إن كل حاجة خلصت", "كل حاجة خلصت" in txt, txt[:200])

    # ---------------- تصدير التقويم ICS
    ics = plus.week_ics()
    text = ics.decode("utf-8")
    check("ICS بيبدأ صح", text.startswith("BEGIN:VCALENDAR\r\n"), text[:40])
    check("ICS بينتهي صح", text.rstrip().endswith("END:VCALENDAR"), text[-40:])
    check("ICS فيه سطور CRLF", "\r\n" in text and "\n\n" not in text)
    check("ICS فيه VERSION 2.0", "VERSION:2.0" in text)
    check("تقويم فاضي مفيهوش أحداث", "BEGIN:VEVENT" not in text)

    exam_day = (dt.date.today() + dt.timedelta(days=5)).isoformat()
    plus.set_exam("fiqh", exam_day)
    text = plus.week_ics().decode("utf-8")
    compact = exam_day.replace("-", "")
    check("امتحان في التقويم", "DTSTART;VALUE=DATE:%s" % compact in text, compact)
    check("اسم الامتحان", "امتحان الفقه" in text, "امتحان" in text)
    check("تنبيه قبل الامتحان بيوم", "TRIGGER:-P1D" in text)
    check("ICS فيه UID", "UID:" in text)
    check("ICS فيه DTSTAMP", "DTSTAMP:" in text)
    check("عدد الأحداث", text.count("BEGIN:VEVENT") == text.count("END:VEVENT"), text.count("BEGIN:VEVENT"))

    # نضيف ملفات متبقية → خطة أسبوع تظهر كأحداث
    plus.mark("fiqh", "درس ١", False)
    plus.mark("alg", "درس ١", False)
    text = plus.week_ics().decode("utf-8")
    check("خطة الأسبوع في التقويم", "مذاكرة:" in text, text.count("BEGIN:VEVENT"))
    check("التقويم فيه فاصل أسطر داخل الوصف", "\\n" in text or "DESCRIPTION:" in text)

    # ---------------- الواجهة
    txt, kb, doc = plus.handle_callback("p:hours")
    check("زر خطة الساعات شغال", "خطة اليوم بالساعات" in txt, txt[:60])
    txt, kb, doc = plus.handle_callback("p:ics")
    check("زر التقويم بيرجّع ملف", doc == "ics", doc)
    txt, kb, doc = plus.handle_command("/hours")
    check("أمر /hours شغال", "خطة اليوم بالساعات" in txt, txt[:60])
    txt, kb, doc = plus.handle_command("/ics")
    check("أمر /ics شغال", doc == "ics", doc)

    keys = [b["callback_data"] for row in plus.menu_rows() for b in row]
    check("زر خطة الساعات في المنيو", "p:hours" in keys, keys[-6:])
    check("زر التقويم في المنيو", "p:ics" in keys, keys[-6:])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات خطة اليوم بالساعات والتقويم ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
