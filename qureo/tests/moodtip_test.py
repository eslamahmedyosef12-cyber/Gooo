#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /moodtip (خطوة على قد طاقتك) + /attendlate (متأخري الحضور)."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-mtip-")
os.environ["DB_PATH"] = str(Path(TMP) / "t.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
UID = 8820016
U2 = 8820017


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(UID, "طالب خطوة", "الثالث الثانوي", "الأزهر", "01000000030")
    db.touch_student(UID, "طالب خطوة", "طالب خطوة")
    ds = plus.today().isoformat()

    # ---------- ١) بدون طاقة: يقترح تسجيلها
    d = plus.mood_step(UID)
    check("مفيش طاقة", d["logged"] is False, d)
    txt = plus.mood_step_text(UID)
    check("النص فيه سجل طاقتك", "/mood 4" in txt, txt[:250])

    # ---------- ٢) طاقة واطية → خطوة صغيرة
    plus._exec("INSERT OR REPLACE INTO px_mood(user_id,day,mood,note,ts) VALUES(?,?,?,?,?)",
               (UID, ds, 2, "", ds + " 08:00:00"))
    plus._exec("INSERT INTO px_srs(user_id,level,qidx,ease,interval_days,reps,due,last) "
               "VALUES(?,?,?,?,?,?,?,?)", (UID, 1, 1, 2.5, 1, 1, ds, ds))
    d = plus.mood_step(UID)
    check("طاقة ٢", d["mood"] == 2, d)
    check("بطاقة مستحقة", d["due"] == 1, d)
    check("خطوة صغيرة = بطاقة واحدة", "cards 1" in d["step"], d["step"])
    txt = plus.mood_step_text(UID)
    check("النص فيه الخطوة", "بطاقة واحدة" in txt, txt[:300])

    # ---------- ٣) طاقة عالية → محاكاة
    plus._exec("UPDATE px_mood SET mood=5 WHERE user_id=? AND day=?", (UID, ds))
    d = plus.mood_step(UID)
    check("طاقة ٥", d["mood"] == 5, d)
    check("الخطوة محاكاة", "/mock" in d["step"], d["step"])

    # ---------- ٤) طاقة متوسطة
    plus._exec("UPDATE px_mood SET mood=3 WHERE user_id=? AND day=?", (UID, ds))
    d = plus.mood_step(UID)
    check("طاقة ٣ = عادي", "امشي عادي" in d["why"], d["why"])

    # ---------- ٥) متأخري الحضور
    plus._ensure_attend()
    check("مفيش متأخرين", plus.attend_late(10) == [], plus.attend_late(10))
    txt = plus.attend_late_text(10)
    check("نص مفيش", "محدش بيتأخر" in txt, txt[:200])

    db.register_user(U2, "طالب متأخر", "الثالث الثانوي", "الأزهر", "01000000031")
    db.touch_student(U2, "طالب متأخر", "طالب متأخر")
    d1 = (plus.today() - dt.timedelta(days=2)).isoformat()
    d2 = (plus.today() - dt.timedelta(days=1)).isoformat()
    # حصة ١: متأخر ٢٥ دقيقة
    plus._exec("INSERT OR REPLACE INTO px_attend(session,user_id,at) VALUES(?,?,?)",
               (d1 + " 08:00:00.000", U2, d1 + " 08:25:00"))
    # حصة ٢: في وقته
    plus._exec("INSERT OR REPLACE INTO px_attend(session,user_id,at) VALUES(?,?,?)",
               (d2 + " 08:00:00.000", U2, d2 + " 08:03:00"))
    # حصة ١: طالب منضبط
    plus._exec("INSERT OR REPLACE INTO px_attend(session,user_id,at) VALUES(?,?,?)",
               (d1 + " 08:00:00.000", UID, d1 + " 08:01:00"))

    rows = plus.attend_late(10, 30)
    check("متأخر واحد", len(rows) == 1, rows)
    r = rows[0]
    check("هو الطالب المتأخر", r["uid"] == U2, r)
    check("مرة واحدة متأخر", r["late"] == 1, r)
    check("متوسط ٢٥", r["avg"] == 25, r)
    check("من حصتين", r["sessions"] == 2, r)

    txt = plus.attend_late_text(10, 30)
    check("النص فيه الاسم", "طالب متأخر" in txt, txt[:400])

    # ---------- ٦) الأوامر مسجلة
    names = set()
    for h in plus.command_handlers():
        try:
            names.update(h.commands)
        except Exception:  # noqa: BLE001
            pass
    check("أمر moodtip مسجل", "moodtip" in names)
    check("أمر attendlate مسجل", "attendlate" in names)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات خطوة الطاقة ومتأخري الحضور ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
