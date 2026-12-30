#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /lessoncheck (جاهز للدرس؟) + /classmood (طاقة الفصل)."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-lcheck-")
os.environ["DB_PATH"] = str(Path(TMP) / "t.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "900001"

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
UID = 8814005
UID2 = 8814006


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(UID, "طالب درس", "الثالث الثانوي", "الأزهر", "01000000003")
    db.touch_student(UID, "طالب درس", "طالب درس")
    t = plus.today()
    ds = t.isoformat()

    # ---------- ١) مدخلات غلط
    r = plus.lesson_check(UID, "x", "y")
    check("مدخلات غلط", not r["ok"] and r.get("why"), r)
    r = plus.lesson_check(UID, 1, 999)
    check("درس مش موجود", not r["ok"] and "بس" in r.get("why", ""), r)

    # ---------- ٢) درس ١ = جاهز
    r = plus.lesson_check(UID, 1, 1)
    check("الدرس الأول جاهز", r["ok"], r)
    txt = plus.lesson_check_text(UID, 1, 1)
    check("النص فيه جاهز", "جاهز تبدأ" in txt, txt[:300])

    # ---------- ٣) درس ٤ بدون الدروس اللي قبله
    r = plus.lesson_check(UID, 1, 4)
    check("الدرس ٤ مش جاهز", not r["ok"], r)
    check("٣ دروس ناقصة", len(r["before"]) == 3, r["before"])
    txt = plus.lesson_check_text(UID, 1, 4)
    check("النص فيه راجع الأول", "راجع الأول" in txt, txt[:400])
    check("النص فيه أقرب درس", "أقرب درس ناقص" in txt, txt[:500])

    # ---------- ٤) بعد فتح الدروس ١..٣
    for ls in (1, 2, 3):
        plus._exec("INSERT OR REPLACE INTO lesson_progress(user_id,level,lesson,seen_at) "
                   "VALUES(?,?,?,?)", (UID, 1, ls, ds + " 10:00:00"))
    r = plus.lesson_check(UID, 1, 4)
    check("بعد الفتح بقى جاهز", r["ok"], r)

    # ---------- ٥) أخطاء كتير توقف الجاهزية
    for q in range(5):
        plus._exec("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
                   "VALUES(?,?,?,?,?,?)", (UID, 1, q, 2, 0, ds + " 11:00:00"))
    r = plus.lesson_check(UID, 1, 4)
    check("٥ أخطاء = مش جاهز", not r["ok"], r)
    check("السبب أخطاء", any("خطأ" in b for b in r["blockers"]), r["blockers"])
    txt = plus.lesson_check_text(UID, 1, 4)
    check("النص فيه الأخطاء", "/weak" in txt, txt[:400])

    # ---------- ٦) طاقة الفصل
    m = plus.class_mood(14)
    check("مفيش طاقة مسجلة", m["students"] == 0, m)
    txt = plus.class_mood_text(14)
    check("نص فاضي", "/mood 4" in txt, txt[:200])

    db.register_user(UID2, "طالب تاني", "الثالث الثانوي", "الأزهر", "01000000004")
    db.touch_student(UID2, "طالب تاني", "طالب تاني")
    plus._exec("INSERT OR REPLACE INTO px_mood(user_id,day,mood,note,ts) VALUES(?,?,?,?,?)",
               (UID, ds, 5, "", ds + " 20:00:00"))
    plus._exec("INSERT OR REPLACE INTO px_mood(user_id,day,mood,note,ts) VALUES(?,?,?,?,?)",
               (UID2, ds, 2, "", ds + " 20:00:00"))
    plus._exec("INSERT OR REPLACE INTO px_mood(user_id,day,mood,note,ts) VALUES(?,?,?,?,?)",
               (UID2, (t - dt.timedelta(days=1)).isoformat(), 1, "",
                (t - dt.timedelta(days=1)).isoformat() + " 20:00:00"))

    m = plus.class_mood(14)
    check("طالبين", m["students"] == 2, m)
    check("متوسط ٢.٧", m["avg"] == 2.7, m["avg"])
    check("واحد طاقته واطية", len(m["low"]) == 1, m["low"])
    check("الواطي هو طالب تاني", "طالب تاني" in m["low"][0]["name"], m["low"])
    txt = plus.class_mood_text(14)
    check("النص فيه تحذير", "طاقة واطية" in txt, txt[:500])

    # ---------- ٧) الأوامر مسجلة
    names = set()
    for h in plus.command_handlers():
        try:
            names.update(h.commands)
        except Exception:  # noqa: BLE001
            pass
    check("أمر lessoncheck مسجل", "lessoncheck" in names)
    check("أمر classmood مسجل", "classmood" in names)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات جاهزية الدرس وطاقة الفصل ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
