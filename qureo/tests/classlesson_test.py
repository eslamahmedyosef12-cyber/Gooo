#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /classlesson (حصة المراجعة الجاية) + /moodresult (طاقتك ونتايج محاكياتك)."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-cl-")
os.environ["DB_PATH"] = str(Path(TMP) / "t.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B = 8822019, 8822020


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    t = plus.today()
    ds = t.isoformat()
    for uid, name in ((A, "طالب أ"), (B, "طالب ب")):
        db.register_user(uid, name, "الثالث الثانوي", "الأزهر", "01000000050")
        db.touch_student(uid, name, name)

    # ---------- ١) مفيش بيانات
    check("مفيش اختيار", plus.class_lesson_pick() == [], plus.class_lesson_pick())
    txt = plus.class_lesson_text()
    check("نص فاضي", "مفيش بيانات" in txt, txt[:200])

    # ---------- ٢) مستوى ١ عليه واقفين وأخطاء
    lv1 = plus.C.index()["levels"][0]
    n1 = int(lv1["n"])
    for uid in (A, B):
        plus._exec("INSERT OR REPLACE INTO lesson_progress(user_id,level,lesson,seen_at) "
                   "VALUES(?,?,?,?)", (uid, n1, 1, ds + " 10:00:00"))
    for q in range(6):
        plus._exec("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
                   "VALUES(?,?,?,?,?,?)", (A, n1, q, 1, 0, ds + " 11:00:00"))
    for i in range(4):
        plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct,answered_at) "
                   "VALUES(?,?,?,?,?)", (A, n1, i, 1 if i == 0 else 0, ds + " 12:00:00"))

    rows = plus.class_lesson_pick()
    check("مستوى واحد", len(rows) == 1, rows)
    r = rows[0]
    check("المستوى ١", r["level"] == n1, r)
    check("٢ واقفين", r["stuck"] == 2, r)
    check("دقة ٢٥", r["acc"] == 25, r)
    check("٦ أخطاء", r["mis"] == 6, r)

    txt = plus.class_lesson_text()
    check("النص فيه الأولوية", "الأولوية" in txt, txt[:300])
    check("النص فيه خطة", "خطة الحصة" in txt, txt[:500])
    check("النص فيه lessonmap", "/lessonmap" in txt, txt[:600])

    # ---------- ٣) طاقتك ونتايج المحاكاة
    txt = plus.mood_result_text(A)
    check("نص فاضي للطاقة", "/mood 4" in txt, txt[:250])

    plus._exec("INSERT OR REPLACE INTO px_mood(user_id,day,mood,note,ts) VALUES(?,?,?,?,?)",
               (A, ds, 5, "", ds + " 08:00:00"))
    d_lo = (t - dt.timedelta(days=2)).isoformat()
    plus._exec("INSERT OR REPLACE INTO px_mood(user_id,day,mood,note,ts) VALUES(?,?,?,?,?)",
               (A, d_lo, 1, "", d_lo + " 08:00:00"))
    plus._exec("INSERT INTO px_mock(user_id,picked,answers,started,deadline,state,score,total) "
               "VALUES(?,?,?,?,?,?,?,?)",
               (A, "[]", "{}", ds + " 11:00:00", ds + " 11:10:00", "done", 9, 10))
    plus._exec("INSERT INTO px_mock(user_id,picked,answers,started,deadline,state,score,total) "
               "VALUES(?,?,?,?,?,?,?,?)",
               (A, "[]", "{}", d_lo + " 11:00:00", d_lo + " 11:10:00", "done", 4, 10))

    d = plus.mood_result_rows(A)
    check("محاكاة طاقة عالية", d["high"]["n"] == 1, d)
    check("٩٠٪", d["high"]["avg"] == 90.0, d)
    check("محاكاة طاقة واطية", d["low"]["n"] == 1, d)
    check("٤٠٪", d["low"]["avg"] == 40.0, d)

    txt = plus.mood_result_text(A)
    check("النص فيه الفرق", "فرق" in txt, txt[:600])

    # ---------- ٤) الأوامر مسجلة
    names = set()
    for h in plus.command_handlers():
        try:
            names.update(h.commands)
        except Exception:  # noqa: BLE001
            pass
    check("أمر classlesson مسجل", "classlesson" in names)
    check("أمر moodresult مسجل", "moodresult" in names)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات حصة المراجعة والطاقة والنتايج ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
