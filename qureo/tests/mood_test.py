#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /mood + /moodweek (طاقتك) و /attendstreak (سلسلة الحضور)."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-mood-")
os.environ["DB_PATH"] = str(Path(TMP) / "t.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
UID = 8813003
OTHER = 8813004


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(UID, "طالب طاقة", "الثالث الثانوي", "الأزهر", "01000000002")
    db.touch_student(UID, "طالب طاقة", "طالب طاقة")
    t = plus.today()

    # ---------- ١) مزاج فاضي
    m = plus.mood_week(UID)
    check("مفيش أيام", m["rows"] == [], m)
    txt = plus.mood_week_text(UID)
    check("نص فاضي", "/mood 4" in txt, txt[:200])

    # ---------- ٢) تسجيل
    ok, msg = plus.mood_log(UID, 4)
    check("تسجيل ٤", ok, msg)
    ok2, _ = plus.mood_log(UID, 5)
    check("تحديث نفس اليوم", ok2)
    rows = plus.mood_days(UID)
    check("يوم واحد بس", len(rows) == 1, rows)
    check("القيمة اتحدثت لـ ٥", rows[0]["mood"] == 5, rows)
    bad, _ = plus.mood_log(UID, 9)
    check("٩ مرفوض", not bad)
    bad2, _ = plus.mood_log(UID, "x")
    check("نص مرفوض", not bad2)

    # ---------- ٣) أيام سابقة + دقة
    for delta, mood, correct in [(2, 5, 1), (3, 1, 0)]:
        d = (t - dt.timedelta(days=delta)).isoformat()
        plus._exec("INSERT OR REPLACE INTO px_mood(user_id,day,mood,note,ts) VALUES(?,?,?,?,?)",
                   (UID, d, mood, "", d + " 20:00:00"))
        for i in range(4):
            plus._exec("INSERT INTO attempts(user_id,level,question,correct,created) "
                       "VALUES(?,?,?,?,?)", (UID, 1, "س%d" % i, 1 if correct else 0,
                                             d + " 18:0%d:00" % i))

    m = plus.mood_week(UID)
    check("٣ أيام", m["days"] == 3, m)
    check("متوسط ٣.٧", m["avg"] == 3.7, m["avg"])
    check("دقة الطاقة العالية ١٠٠", m["hi"] == 100, m)
    check("دقة الطاقة الواطية ٠", m["lo"] == 0, m)
    check("سلسلة يوم واحد (امبارح مش مسجل)", m["streak"] == 1, m["streak"])
    yday = (t - dt.timedelta(days=1)).isoformat()
    plus._exec("INSERT OR REPLACE INTO px_mood(user_id,day,mood,note,ts) VALUES(?,?,?,?,?)",
               (UID, yday, 3, "", yday + " 20:00:00"))
    check("السلسلة بقت ٤", plus.mood_week(UID)["streak"] == 4, plus.mood_week(UID)["streak"])
    txt = plus.mood_week_text(UID)
    check("النص فيه الفرق", "دقتك أعلى بـ" in txt, txt[:600])
    check("النص فيه السلسلة", "مسجل ورا بعض" in txt, txt[:600])

    # ---------- ٤) سلسلة الحضور
    plus._ensure_attend()
    a = plus.attend_streak(UID)
    check("مفيش حصص", a["total"] == 0, a)
    txt = plus.attend_streak_text(UID)
    check("نص مفيش حصص", "/here" in txt, txt[:200])

    days = [t - dt.timedelta(days=4), t - dt.timedelta(days=3), t - dt.timedelta(days=2),
            t - dt.timedelta(days=1), t]
    for i, d in enumerate(days):
        sess = d.isoformat() + " 08:00:00.000"
        plus._exec("INSERT OR REPLACE INTO px_attend(session,user_id,at) VALUES(?,?,?)",
                   (sess, OTHER, sess))
        if i in (0, 3, 4):  # حضر ١، ٤، ٥ — غاب ٢، ٣
            plus._exec("INSERT OR REPLACE INTO px_attend(session,user_id,at) VALUES(?,?,?)",
                       (sess, UID, sess))

    a = plus.attend_streak(UID)
    check("٥ حصص", a["total"] == 5, a)
    check("حضر ٣", a["mine"] == 3, a)
    check("سلسلة حالية ٢", a["cur"] == 2, a)
    check("أطول سلسلة ٢", a["best"] == 2, a)
    check("آخر غياب", a["last_missed"] == (t - dt.timedelta(days=2)).isoformat(), a)
    txt = plus.attend_streak_text(UID)
    check("النص فيه النسبة", "60%" in txt, txt[:300])
    check("النص فيه السلسلة", "سلسلتك الحالية" in txt, txt[:400])

    # ---------- ٥) الأوامر مسجلة
    names = set()
    for h in plus.command_handlers():
        try:
            names.update(h.commands)
        except Exception:  # noqa: BLE001
            pass
    for c in ("mood", "moodweek", "attendstreak"):
        check("أمر %s مسجل" % c, c in names)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات الطاقة وسلسلة الحضور ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
