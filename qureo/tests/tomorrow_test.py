#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /tomorrow (خطة بكرة) + /parentcard (كارت الأهل)."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-tmr-")
os.environ["DB_PATH"] = str(Path(TMP) / "t.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
UID = 8821018


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(UID, "طالب بكرة", "الثالث الثانوي", "الأزهر", "01000000040")
    db.touch_student(UID, "طالب بكرة", "طالب بكرة")
    t = plus.today()
    ds = t.isoformat()

    # ---------- ١) مفيش حاجة
    d = plus.tomorrow_plan(UID)
    check("مفيش امتحان", d["exam_left"] is None, d)
    check("مفيش بطاقات", d["due"] == 0, d)
    txt = plus.tomorrow_plan_text(UID)
    check("النص فيه درس جديد جاهز", "درس جديد جاهز" in txt, txt[:300])

    # ---------- ٢) بطاقات مستحقة بكرة
    plus._exec("INSERT INTO px_srs(user_id,level,qidx,ease,interval_days,reps,due,last) "
               "VALUES(?,?,?,?,?,?,?,?)",
               (UID, 1, 1, 2.5, 1, 1, (t + dt.timedelta(days=1)).isoformat(), ds))
    d = plus.tomorrow_plan(UID)
    check("بطاقة واحدة مستحقة", d["due"] == 1, d)
    txt = plus.tomorrow_plan_text(UID)
    check("النص فيه البطاقة", "بطاقة مستحقة" in txt, txt[:400])

    # ---------- ٣) امتحان بكرة + خطة
    plus.set_exam_date(UID, (t + dt.timedelta(days=1)).isoformat())
    d = plus.tomorrow_plan(UID)
    check("امتحان بكرة", d["exam_left"] == 1, d)
    txt = plus.tomorrow_plan_text(UID)
    check("النص فيه بكرة", "بكرة" in txt, txt[:300])
    check("النص فيه examcheck", "/examcheck" in txt, txt[:600])

    # ---------- ٤) امتحان بعد ١٠ أيام
    plus.set_exam_date(UID, (t + dt.timedelta(days=10)).isoformat())
    txt = plus.tomorrow_plan_text(UID)
    check("النص فيه ١٠ أيام", "10" in txt, txt[:300])

    # ---------- ٥) كارت الأهل فاضي
    txt = plus.parent_card_text(UID)
    check("كارت فاضي", "مفيش نشاط" in txt, txt[:250])

    # ---------- ٦) كارت فيه بيانات
    for i in range(6):
        plus._exec("INSERT INTO attempts(user_id,level,question,correct,created) "
                   "VALUES(?,?,?,?,?)", (UID, 1, "س%d" % i, 1 if i < 5 else 0,
                                         ds + " 10:00:00"))
    plus._exec("INSERT INTO px_focus(user_id,minutes,started,ends,state) VALUES(?,?,?,?,?)",
               (UID, 30, ds + " 09:00:00", ds + " 09:30:00", "done"))
    plus._exec("INSERT OR REPLACE INTO lesson_progress(user_id,level,lesson,seen_at) "
               "VALUES(?,?,?,?)", (UID, 1, 1, ds + " 09:00:00"))
    plus._exec("UPDATE students SET xp=120, streak=4 WHERE user_id=?", (UID,))

    c = plus.parent_card(UID)
    check("٦ أسئلة", c["q"] == 6, c)
    check("دقة ٨٣", c["acc"] == 83, c)
    check("٣٠ دقيقة تركيز", c["focus"] == 30, c)
    check("درس واحد", c["lessons"] == 1, c)
    check("اسم الطالب", c["name"] == "طالب بكرة", c)

    txt = plus.parent_card_text(UID)
    check("النص فيه الاسم", "طالب بكرة" in txt, txt[:300])
    check("النص فيه الدقة", "83%" in txt, txt[:400])
    check("النص فيه جاهز", "جاهز" in txt, txt[:600])

    # ---------- ٧) الأوامر مسجلة
    names = set()
    for h in plus.command_handlers():
        try:
            names.update(h.commands)
        except Exception:  # noqa: BLE001
            pass
    check("أمر tomorrow مسجل", "tomorrow" in names)
    check("أمر parentcard مسجل", "parentcard" in names)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات خطة بكرة وكارت الأهل ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
