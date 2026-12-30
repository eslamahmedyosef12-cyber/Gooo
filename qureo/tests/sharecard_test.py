#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /sharecard (كارت الإنجاز) + /classsrs (بطاقات الفصل المستحقة)."""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-card-")
os.environ["DB_PATH"] = str(Path(TMP) / "t.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
UID = 8816008
UID2 = 8816009


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(UID, "طالب كارت", "الثالث الثانوي", "الأزهر", "01000000006")
    db.touch_student(UID, "طالب كارت", "طالب كارت")
    ds = plus.today().isoformat()

    # ---------- ١) كارت فاضي
    c = plus.badge_card(UID)
    check("مفيش نقاط", c["xp"] == 0 and c["answered"] == 0, c)
    txt = plus.badge_card_text(UID)
    check("نص فاضي", "لسه مفيش أرقام" in txt, txt[:200])

    # ---------- ٢) كارت مليان
    plus._exec("UPDATE students SET xp=250, streak=6, best_streak=11, last_level=3, "
               "answered=140 WHERE user_id=?", (UID,))
    plus._exec("INSERT OR REPLACE INTO px_badges(user_id,code,ts) VALUES(?,?,?)",
               (UID, "b1", ds + " 10:00:00"))
    plus._exec("INSERT OR REPLACE INTO px_badges(user_id,code,ts) VALUES(?,?,?)",
               (UID, "b2", ds + " 10:00:00"))
    plus._exec("INSERT OR REPLACE INTO px_certs(user_id,kind,ref,code,created) VALUES(?,?,?,?,?)",
               (UID, "level", "3", "QR-3-ABCDE", ds + " 10:00:00"))

    c = plus.badge_card(UID)
    check("٢٥٠ XP", c["xp"] == 250, c)
    check("سلسلة ٦", c["streak"] == 6, c)
    check("٢ شارات", c["badges"] == 2, c)
    check("شهادة واحدة", c["certs"] == 1, c)
    check("لينك دعوة", "t.me/" in c["link"], c["link"])

    txt = plus.badge_card_text(UID)
    check("النص فيه XP", "250" in txt, txt[:400])
    check("النص فيه السلسلة", "6" in txt, txt[:400])
    check("النص فيه الشهادات", "شهادات" in txt, txt[:500])
    check("النص فيه اللينك", "t.me/" in txt, txt[:600])

    # ---------- ٣) بطاقات الفصل
    d = plus.class_srs()
    check("مفيش بطاقات", d["rows"] == [], d)
    txt = plus.class_srs_text()
    check("نص فاضي", "مفيش بطاقات مستحقة" in txt, txt[:200])

    plus._exec("INSERT INTO px_srs(user_id,level,qidx,ease,interval_days,reps,due,last) "
               "VALUES(?,?,?,?,?,?,?,?)", (UID, 1, 1, 2.5, 1, 1, ds, ds))
    plus._exec("INSERT INTO px_srs(user_id,level,qidx,ease,interval_days,reps,due,last) "
               "VALUES(?,?,?,?,?,?,?,?)", (UID, 1, 2, 2.5, 1, 1, ds, ds))
    plus._exec("INSERT INTO px_srs(user_id,level,qidx,ease,interval_days,reps,due,last) "
               "VALUES(?,?,?,?,?,?,?,?)", (UID, 1, 3, 2.5, 1, 1, ds, ds))
    db.register_user(UID2, "طالب تاني", "الثالث الثانوي", "الأزهر", "01000000007")
    db.touch_student(UID2, "طالب تاني", "طالب تاني")
    plus._exec("INSERT INTO px_srs(user_id,level,qidx,ease,interval_days,reps,due,last) "
               "VALUES(?,?,?,?,?,?,?,?)", (UID2, 1, 1, 2.5, 1, 1, ds, ds))
    # بطاقة مش مستحقة (بكرة) — متعدش
    plus._exec("INSERT INTO px_srs(user_id,level,qidx,ease,interval_days,reps,due,last) "
               "VALUES(?,?,?,?,?,?,?,?)", (UID2, 1, 9, 2.5, 1, 1,
                                           (plus.today() + __import__("datetime").timedelta(days=3)
                                            ).isoformat(), ds))

    d = plus.class_srs()
    check("طالبين", d["students"] == 2, d)
    check("٤ بطاقات مستحقة", d["total"] == 4, d)
    check("الأول عنده ٣", d["rows"][0]["n"] == 3, d["rows"])
    check("الاسم ظاهر", d["rows"][0]["name"] == "طالب كارت", d["rows"][0])

    txt = plus.class_srs_text()
    check("النص فيه العدد", "<b>4</b>" in txt, txt[:300])
    check("النص فيه الاسم", "طالب كارت" in txt, txt[:400])

    # ---------- ٤) الأوامر مسجلة
    names = set()
    for h in plus.command_handlers():
        try:
            names.update(h.commands)
        except Exception:  # noqa: BLE001
            pass
    check("أمر sharecard مسجل", "sharecard" in names)
    check("أمر classsrs مسجل", "classsrs" in names)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات كارت الإنجاز وبطاقات الفصل ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
