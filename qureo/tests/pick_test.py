#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /pick (اختيار طالب عشوائي) + /moodtop (ترتيب الفصل بالطاقة)."""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-pick-")
os.environ["DB_PATH"] = str(Path(TMP) / "t.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
UIDS = (8824023, 8824024, 8824025)


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    ds = plus.today().isoformat()

    # ---------- ١) مفيش طلاب
    check("مفيش اختيار", plus.pick_student(1) == [], plus.pick_student(1))
    txt = plus.pick_student_text(1)
    check("نص فاضي", "مفيش طلاب" in txt, txt[:200])

    # ---------- ٢) ٣ طلاب
    for i, uid in enumerate(UIDS):
        name = "طالب %d" % (i + 1)
        db.register_user(uid, name, "الثالث الثانوي", "الأزهر", "0100000007%d" % i)
        db.touch_student(uid, name, name)

    one = plus.pick_student(1)
    check("طالب واحد", len(one) == 1, one)
    check("اسم موجود", one[0]["name"] in ("طالب 1", "طالب 2", "طالب 3"), one)
    three = plus.pick_student(3)
    check("٣ طلاب", len(three) == 3, three)
    check("مفيش تكرار", len({r["uid"] for r in three}) == 3, three)
    many = plus.pick_student(10)
    check("مش أكتر من العدد", len(many) == 3, many)
    exc = plus.pick_student(5, exclude=[UIDS[0], UIDS[1]])
    check("الاستبعاد شغال", len(exc) == 1 and exc[0]["uid"] == UIDS[2], exc)

    txt = plus.pick_student_text(2)
    check("النص فيه طالبين", txt.count("طالب ") >= 2, txt[:300])

    # ---------- ٣) ترتيب الطاقة
    check("مفيش طاقة", plus.mood_top() == [], plus.mood_top())
    txt = plus.mood_top_text()
    check("نص فاضي", "/mood 4" in txt, txt[:250])

    plus._exec("INSERT OR REPLACE INTO px_mood(user_id,day,mood,note,ts) VALUES(?,?,?,?,?)",
               (UIDS[0], ds, 5, "", ds + " 08:00:00"))
    plus._exec("INSERT OR REPLACE INTO px_mood(user_id,day,mood,note,ts) VALUES(?,?,?,?,?)",
               (UIDS[1], ds, 2, "", ds + " 08:00:00"))
    plus._exec("INSERT OR REPLACE INTO px_mood(user_id,day,mood,note,ts) VALUES(?,?,?,?,?)",
               (UIDS[2], ds, 1, "", ds + " 08:00:00"))

    rows = plus.mood_top()
    check("٣ طلاب", len(rows) == 3, rows)
    check("الأقل طاقة الأول", rows[0]["uid"] == UIDS[2], rows[0])
    check("متوسطه ١", rows[0]["avg"] == 1.0, rows[0])
    check("الأعلى الآخر", rows[-1]["uid"] == UIDS[0], rows[-1])

    txt = plus.mood_top_text()
    check("النص فيه الأقل", "الأقل طاقة" in txt, txt[:300])

    # ---------- ٤) الأوامر مسجلة
    names = set()
    for h in plus.command_handlers():
        try:
            names.update(h.commands)
        except Exception:  # noqa: BLE001
            pass
    check("أمر pick مسجل", "pick" in names)
    check("أمر moodtop مسجل", "moodtop" in names)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات اختيار الطالب وترتيب الطاقة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
