#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار أيام التذكير /reminddays ودروس الطلاب /lessons (كوريو).

    python tests/reminddays_lessons_test.py
"""
import asyncio
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-rd-")
os.environ["DB_PATH"] = str(Path(TMP) / "rd.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import content as C  # noqa: E402
import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B, Cc = 9971, 9972, 9973


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


async def run():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "أحمد"), (B, "منى"), (Cc, "سامي")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "01000000000")
        db.touch_student(uid, name, name)
        plus.set_quiet(uid, "off")

    # ---------- أيام التذكير: الافتراضي كل الأيام
    check("الافتراضي كل الأيام", plus.remind_days(A) == set(range(7)), plus.remind_days(A))
    check("النهارده مفعّل", plus.remind_day_ok(A) is True)
    text = plus.remind_days_text(A)
    check("النص فيه كل الأيام", "هيوصلك تذكير" in text, text[:150])
    kb = plus.remind_days_kb(A)
    labels = [b.text for row in kb.inline_keyboard for b in row]
    check("٧ أزرار أيام", len([x for x in labels if x.startswith("✅")]) == 7, labels)

    # ---------- نقفل يوم واحد
    days = plus.toggle_remind_day(A, 4)  # الجمعة
    check("الجمعة اتقفلت", 4 not in days and len(days) == 6, days)
    friday = dt.date(2027, 1, 1)  # 2027-01-01 جمعة
    check("التاريخ ده جمعة", friday.weekday() == 4, friday.weekday())
    check("مفيش تذكير الجمعة", plus.remind_day_ok(A, friday) is False)
    check("في تذكير السبت", plus.remind_day_ok(A, friday + dt.timedelta(days=1)) is True)
    check("محفوظ في التفضيلات", plus.pref(A, "global", "remind_days") == "0,1,2,3,5,6",
          plus.pref(A, "global", "remind_days"))

    # ---------- نقفل الكل
    plus.set_remind_days(A, [])
    check("كل الأيام مقفولة", plus.remind_days(A) == set(), plus.remind_days(A))
    text = plus.remind_days_text(A)
    check("النص بيحذر", "مفيش أي يوم" in text, text[:150])
    # نرجّع يوم واحد
    plus.toggle_remind_day(A, 0)
    check("رجعنا الاثنين", plus.remind_days(A) == {0}, plus.remind_days(A))

    # ---------- تذكير ما يبعتش في يوم مقفول
    plus.set_reminder_at(A, "00:00")
    plus.set_reminder_at(B, "00:00")
    t = plus.today()
    plus.set_pref(A, "global", "remind_days", str((t.weekday() + 1) % 7))  # بكره بس
    plus.set_pref(B, "global", "remind_days", str(t.weekday()))           # النهارده
    targets = dict((uid, txt) for uid, txt, _kb in plus.reminder_targets())
    check("أحمد مش في التذكير النهارده", A not in targets, list(targets))
    check("منى في التذكير النهارده", B in targets, list(targets))

    # ---------- دروس بتقف عندها
    rows, total = plus.lesson_dropoff()
    check("مفيش بيانات دروس", rows == [] and total == 0, (rows, total))
    text = plus.dropoff_text()
    check("النص بيشرح الفاضي", "مفيش بيانات" in text, text[:150])

    # أحمد ومنى فتحوا الدرس ١ و٢؛ أحمد كمّل تمارين ١، منى كمّلت ٢ — الدرس ٢ أسهل
    with db.connection() as c:
        for uid in (A, B, Cc):
            c.execute("INSERT OR REPLACE INTO lesson_progress(user_id,level,lesson) VALUES(?,1,1)", (uid,))
            c.execute("INSERT OR REPLACE INTO lesson_progress(user_id,level,lesson) VALUES(?,1,2)", (uid,))
        c.execute("INSERT OR REPLACE INTO exercise_marks(user_id,level,lesson,ex_index) "
                  "VALUES(?,1,1,0)", (A,))
        for uid in (A, B, Cc):
            c.execute("INSERT OR REPLACE INTO exercise_marks(user_id,level,lesson,ex_index) "
                      "VALUES(?,1,2,0)", (uid,))

    rows, total = plus.lesson_dropoff()
    check("دروس ظهرت", len(rows) == 2 and total == 2, (rows, total))
    check("الدرس الأصعب الأول (١)", int(rows[0]["lesson"]) == 1, rows[0])
    check("٣ فتحوا", int(rows[0]["opened"]) == 3, rows[0])
    check("١ كمّل", int(rows[0]["marked"]) == 1, rows[0])
    check("الدرس ٢ كله كمّل", int(rows[1]["marked"]) == 3, rows[1])

    text = plus.dropoff_text()
    check("النص فيه الدرس ١", "م1 درس 1" in text, text[:300])
    check("النص فيه النسبة", "33%" in text, text)
    check("النص فيه عنوان الدرس", plus.lesson_title(1, 1)[:12] in text, text[:400])
    check("النص فيه العدد", "2" in text, text)

    # ---------- الأمر متسجل
    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    check("الأمر /reminddays متسجل", any(c and "reminddays" in c for c in handlers), handlers)
    check("الأمر /lessons متسجل", any(c and "lessons" in c for c in handlers), handlers)

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات أيام التذكير والدروس ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
