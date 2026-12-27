#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: أولوية الامتحانات /exampriority + تذكير ليوم /remindon (البوت الخاص).

    python yosefbot/tests/exampriority_remindon_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-ep-")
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


def ahead(offset):
    return (dt.date.fromisoformat(plus.today()) + dt.timedelta(days=offset)).isoformat()


def behind(offset):
    return (dt.date.fromisoformat(plus.today()) - dt.timedelta(days=offset)).isoformat()


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}, {"t": "الصلاة"}, {"t": "الزكاة"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}]},
    ])

    # ---------- فاضي
    st = plus.load()
    check("مفيش امتحانات", "مفيش امتحانات جاية" in plus.exam_priority_text(st),
          plus.exam_priority_text(st)[:150])

    # ---------- أولوية
    st = plus.load()
    st["exams"] = {"fiqh": ahead(2), "alg": ahead(10), "old": behind(3)}
    st["items"] = {"fiqh::الوضوء": {"done": behind(1)}}
    plus.save(st)

    rows = plus.exam_priority_rows()
    check("امتحانين جايين", [r["sid"] for r in rows] == ["fiqh", "alg"], rows)
    check("العدّاد", rows[0]["days"] == 2, rows[0])
    check("الفاضل", rows[0]["left"] == 2, rows[0])
    check("الفات مستبعد", all(r["sid"] != "old" for r in rows), rows)

    txt = plus.exam_priority_text()
    check("عنوان الأولوية", "أولوية امتحاناتك" in txt, txt[:200])
    check("فيه بعد يومين", "بعد 2 يوم" in txt, txt[:300])
    check("فيه الفاضل", "فاضل <b>2</b>" in txt, txt[:400])
    check("فيه النصيحة", "/examplan" in txt, txt[:600])

    # امتحان النهارده
    st = plus.load()
    st["exams"] = {"fiqh": ahead(0)}
    plus.save(st)
    today_txt = plus.exam_priority_text()
    check("النهارده", "النهارده" in today_txt and "ذاكر له بس" in today_txt, today_txt[:300])

    # ---------- تذكير ليوم
    check("قائمة فاضية", "مفيش تذكيرات ليوم معيّن" in plus.once_reminders_text(),
          plus.once_reminders_text()[:150])

    ok, msg = plus.add_once_reminder(ahead(5), "امتحان الفقه")
    check("اتسجل", ok is True and "امتحان الفقه" in msg, msg)
    ok, msg = plus.add_once_reminder(ahead(1), "راجع الباب", "18:30")
    check("بوقت", ok is True and "18:30" in msg, msg)
    ok, msg = plus.add_once_reminder(behind(1), "فات")
    check("تاريخ فات", ok is False and "فات" in msg, msg)
    ok, msg = plus.add_once_reminder("x", "نص")
    check("تاريخ غلط", ok is False and "2027-01-05" in msg, msg)
    ok, msg = plus.add_once_reminder(ahead(3), "   ")
    check("نص فاضي", ok is False and "اكتب التذكير" in msg, msg)
    ok, msg = plus.add_once_reminder(ahead(3), "نص", "25")
    check("وقت غلط", ok is False and "18:30" in msg, msg)

    rows = plus.once_reminder_rows()
    check("تذكيرين", len(rows) == 2, rows)
    check("الترتيب", rows[0]["date"] == ahead(1), rows)

    txt = plus.once_reminders_text()
    check("عنوان التذكيرات", "تذكيرات أيام معيّنة" in txt, txt[:200])
    check("فيه النص", "امتحان الفقه" in txt and "راجع الباب" in txt, txt[:400])
    check("فيه المسح", "/remindon del 1" in txt, txt[:600])

    # ---------- التوصيل
    due = plus.due_reminders(now=dt.datetime.fromisoformat(ahead(1) + "T19:00:00"))
    check("التذكير بيوصل", any("راجع الباب" in d for d in due), due)
    due2 = plus.due_reminders(now=dt.datetime.fromisoformat(ahead(1) + "T19:00:00"))
    check("مش بيتبعت تاني", not any("راجع الباب" in d for d in due2), due2)

    # ---------- المسح
    ok, msg = plus.del_once_reminder(1)
    check("اتمسح", ok is True, msg)
    rows = plus.once_reminder_rows()
    check("فضل واحد", len(rows) == 1, rows)
    ok, msg = plus.del_once_reminder(9)
    check("رقم غلط", ok is False and "مفيش تذكير" in msg, msg)

    # ---------- من الأوامر
    out = plus.handle_command("/exampriority")
    check("أمر exampriority", out and "أولوية امتحاناتك" in out[0], (out or [None])[0])
    out = plus.handle_command("/أولوية_امتحاناتي")
    check("العربي أولوية", out and "أولوية امتحاناتك" in out[0], (out or [None])[0])
    out = plus.handle_command("/remindon")
    check("أمر القائمة", out and "تذكيرات أيام معيّنة" in out[0], (out or [None])[0])
    out = plus.handle_command("/remindon " + ahead(4) + " نص جديد")
    check("أمر الإضافة", out and "اتسجل تذكير" in out[0], (out or [None])[0])
    out = plus.handle_command("/remindon del 1")
    check("أمر المسح", out and "اتمسح" in out[0], (out or [None])[0])
    out = plus.handle_command("/تذكير_بيوم")
    check("العربي تذكير", out and "تذكيرات أيام معيّنة" in out[0], (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه exampriority", "/exampriority" in h, "")
    check("الدليل فيه remindon", "/remindon" in h, "")
    check("مفيش تكرار", h.count("/exampriority") == 1 and h.count("/remindon") == 1, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات أولوية الامتحانات والتذكير اليومي ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
