#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /cardsnooze (تأجيل بطاقة) + /srsreset (تصفير بطاقة) — كوريو.

    python tests/cardsnooze_srsreset_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-csn-")
os.environ["DB_PATH"] = str(Path(TMP) / "csn.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 270501


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "يوسف", "تالتة ثانوي", "معهد", "01000000001")
    db.touch_student(U, "يوسف", "يوسف")
    t = plus.today()

    # ---------- ١) مفيش بطاقات
    ok, msg = plus.card_snooze(U, "3", "2", "3")
    check("مفيش بطاقة مرفوض", ok is False, msg)
    check("الرسالة بتقول ضيفها", "srsadd" in msg, msg)
    ok, msg = plus.card_reset(U, "3", "2")
    check("تصفير بطاقة مش موجودة مرفوض", ok is False, msg)

    # ---------- ٢) بطاقة مستحقة النهارده
    plus._exec("INSERT INTO px_srs(user_id,level,qidx,ease,interval_days,reps,lapses,due) "
               "VALUES(?,?,?,?,?,?,?,?)",
               (U, 3, 1, 2.5, 3, 2, 1, t.isoformat()))
    check("البطاقة مستحقة", len(plus.srs_due(U)) == 1, plus.srs_due(U))

    ok, msg = plus.card_snooze(U, "3", "2", "3")
    check("التأجيل نجح", ok is True, msg)
    due = (t + dt.timedelta(days=3)).isoformat()
    check("الرسالة فيها التاريخ", due in msg, msg)
    check("الرسالة فيها المدة", "3 يوم" in msg, msg)
    check("البطاقة مش مستحقة بعد التأجيل", len(plus.srs_due(U)) == 0, plus.srs_due(U))
    row = plus._one("SELECT due FROM px_srs WHERE user_id=? AND level=? AND qidx=?", (U, 3, 1))
    check("due اتغير", str(row["due"]) == due, row)

    ok, msg = plus.card_snooze(U, "3", "2", "0")
    check("صفر يوم مرفوض", ok is False, msg)
    ok, msg = plus.card_snooze(U, "3", "2", "40")
    check("أكتر من ٣٠ يوم مرفوض", ok is False, msg)
    ok, msg = plus.card_snooze(U, "3", "x", "2")
    check("سؤال مش رقم مرفوض", ok is False, msg)
    ok, msg = plus.card_snooze(U, "3", "99", "2")
    check("بطاقة مش موجودة مرفوض", ok is False, msg)

    # ---------- ٣) تصفير البطاقة
    ok, msg = plus.card_reset(U, "3", "2")
    check("التصفير نجح", ok is True, msg)
    check("الرسالة فيها التكرار والنسيان", "2 تكرار" in msg and "1 نسيان" in msg, msg)
    row = plus._one("SELECT reps, interval_days, due, ease FROM px_srs "
                    "WHERE user_id=? AND level=? AND qidx=?", (U, 3, 1))
    check("التكرار صفر", int(row["reps"]) == 0, row)
    check("الفاصل صفر", int(row["interval_days"]) == 0, row)
    check("سهولة رجعت ٢٫٥", float(row["ease"]) == 2.5, row)
    check("مستحقة النهارده", str(row["due"]) == t.isoformat(), row)
    check("البطاقة رجعت مستحقة", len(plus.srs_due(U)) == 1, plus.srs_due(U))

    ok, msg = plus.card_reset(U, "3", "99")
    check("تصفير بطاقة مش موجودة مرفوض", ok is False, msg)
    ok, msg = plus.card_reset(U, "", "")
    check("من غير أرقام مرفوض", ok is False, msg)

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
