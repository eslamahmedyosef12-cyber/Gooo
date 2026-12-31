#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /cardsexport (ملف البطاقات) + /attendcsv (ملف الحضور)."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-cex-")
os.environ["DB_PATH"] = str(Path(TMP) / "t.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
UID = 8826028


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(UID, "طالب ملف", "الثالث الثانوي", "الأزهر", "01000000090")
    db.touch_student(UID, "طالب ملف", "طالب ملف")
    ds = plus.today().isoformat()

    # ---------- ١) ملف بطاقات فاضي
    csv = plus.cards_csv(UID)
    lines = [x for x in csv.split("\n") if x.strip()]
    check("هيدر بس", len(lines) == 1, csv)
    check("الهيدر فيه السؤال", "السؤال" in lines[0], lines[0])
    check("اسم الملف", plus.cards_csv_name().startswith("qureo-cards-"), plus.cards_csv_name())

    # ---------- ٢) بطاقات
    plus._exec("INSERT INTO px_srs(user_id,level,qidx,ease,interval_days,reps,due,last) "
               "VALUES(?,?,?,?,?,?,?,?)", (UID, 1, 0, 2.5, 1, 2, ds, ds))
    plus._exec("INSERT INTO px_srs(user_id,level,qidx,ease,interval_days,reps,due,last) "
               "VALUES(?,?,?,?,?,?,?,?)", (UID, 1, 1, 2.5, 1, 1, ds, ds))
    csv = plus.cards_csv(UID)
    lines = [x for x in csv.split("\n") if x.strip()]
    # بطاقة واحدة بس (سؤال تاني في المستوى مش موجود) — السطر اللي مش ليه سؤال بيتشال
    check("سطرين (هيدر + بطاقة)", len(lines) == 2, csv)
    check("فيه مراجعات ٢", ",2," in csv, csv)
    check("BOM موجود", csv.startswith("\ufeff"), csv[:5])
    check("مفيش فاصلة زيادة في السؤال",
          all(len(x.split(",")) == 5 for x in lines), lines)

    # ---------- ٣) ملف الحضور فاضي
    plus._ensure_attend()
    csv2 = plus.attend_csv(UID)
    l2 = [x for x in csv2.split("\n") if x.strip()]
    check("هيدر حضور بس", len(l2) == 1, csv2)
    check("اسم ملف الحضور", plus.attend_csv_name().startswith("qureo-attend-"),
          plus.attend_csv_name())

    # ---------- ٤) حضور
    sess = (plus.today() - dt.timedelta(days=1)).isoformat() + " 08:00:00.000"
    plus._exec("INSERT OR REPLACE INTO px_attend(session,user_id,at) VALUES(?,?,?)",
               (sess, UID, sess[:19]))
    csv2 = plus.attend_csv(UID)
    l2 = [x for x in csv2.split("\n") if x.strip()]
    check("٢ سطور", len(l2) == 2, csv2)
    check("فيه التاريخ", plus.today().isoformat()[:7] in csv2, csv2)

    # ---------- ٥) الأوامر مسجلة
    names = set()
    for h in plus.command_handlers():
        try:
            names.update(h.commands)
        except Exception:  # noqa: BLE001
            pass
    check("أمر cardsexport مسجل", "cardsexport" in names)
    check("أمر attendcsv مسجل", "attendcsv" in names)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات ملف البطاقات وملف الحضور ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
