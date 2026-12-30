#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /activity (تقويم النشاط) + /deleteaccount (مسح البيانات)."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-act-")
os.environ["DB_PATH"] = str(Path(TMP) / "t.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
UID = 8815007


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(UID, "طالب نشاط", "الثالث الثانوي", "الأزهر", "01000000005")
    db.touch_student(UID, "طالب نشاط", "طالب نشاط")
    t = plus.today()

    # ---------- ١) تقويم فاضي
    a = plus.activity_days(UID, 4)
    check("مفيش نشاط", a["active"] == 0, a)
    txt = plus.activity_text(UID, 4)
    check("نص فاضي", "/daily" in txt, txt[:200])

    # ---------- ٢) أيام نشاط
    for delta, nq in [(0, 12), (1, 4), (2, 4), (5, 1)]:
        d = (t - dt.timedelta(days=delta)).isoformat()
        for i in range(nq):
            plus._exec("INSERT INTO attempts(user_id,level,question,correct,created) "
                       "VALUES(?,?,?,?,?)", (UID, 1, "س%d" % i, 1, d + " 18:00:00"))
    plus._exec("INSERT INTO px_focus(user_id,minutes,started,ends,state) VALUES(?,?,?,?,?)",
               (UID, 25, t.isoformat() + " 09:00:00", t.isoformat() + " 09:25:00", "done"))

    a = plus.activity_days(UID, 4)
    check("٤ أيام نشاط", a["active"] == 4, a)
    check("سلسلة حالية ٣", a["cur"] == 3, a["cur"])
    check("أطول سلسلة ٣", a["best"] == 3, a["best"])
    check("النهارده فيه ١٢ سؤال", a["days"][t.isoformat()]["q"] == 12, a["days"].get(t.isoformat()))
    check("النهارده فيه تركيز", a["days"][t.isoformat()]["f"] == 25, a["days"].get(t.isoformat()))

    txt = plus.activity_text(UID, 4)
    check("النص فيه نشطت", "نشطت في" in txt, txt[:300])
    check("النص فيه المفتاح", "يوم قوي" in txt, txt[:600])
    check("النص فيه ٤ أسابيع", "آخر 4 أسبوع" in txt, txt[:200])

    # ---------- ٣) مسح البيانات: عرض الأول
    rows = plus.account_rows(UID)
    check("فيه صفوف", rows.get("attempts", 0) == 21, rows)
    check("فيه تسجيل", rows.get("registrations", 0) == 1, rows)
    txt = plus.account_delete_text(UID)
    check("النص فيه تأكيد", "/deleteaccount confirm" in txt, txt[:400])
    check("النص فيه العدد", "سطر" in txt, txt[:400])
    check("مفيش مسح قبل التأكيد", plus.account_rows(UID).get("attempts") == 21)

    # ---------- ٤) المسح الفعلي
    removed = plus.account_delete(UID)
    check("اتمسح ٢١ محاولة", removed.get("attempts") == 21, removed)
    check("مفيش صفوف بعد المسح", plus.account_rows(UID) == {}, plus.account_rows(UID))
    check("الطالب نفسه اتمسح",
          not (db.connection().__enter__().execute(
              "SELECT 1 FROM students WHERE user_id=?", (UID,)).fetchone()))
    check("النص بعد المسح", "مفيش بيانات مسجلة" in plus.account_delete_text(UID))

    # ---------- ٥) الأوامر مسجلة
    names = set()
    for h in plus.command_handlers():
        try:
            names.update(h.commands)
        except Exception:  # noqa: BLE001
            pass
    check("أمر activity مسجل", "activity" in names)
    check("أمر deleteaccount مسجل", "deleteaccount" in names)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات تقويم النشاط ومسح البيانات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
