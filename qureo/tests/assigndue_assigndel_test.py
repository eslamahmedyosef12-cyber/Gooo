#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /assigndue (موعد الواجب) + /assigndel (مسح واجب) — كوريو.

    python tests/assigndue_assigndel_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-ad-")
os.environ["DB_PATH"] = str(Path(TMP) / "ad.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(240501, "يوسف", "تالتة ثانوي", "معهد", "01000000001")
    db.touch_student(240501, "يوسف", "يوسف")

    # ---------- ١) من غير واجبات
    ok, msg = plus.assign_due("1", "2027-01-05")
    check("مفيش واجب رقم ١", ok is False, msg)
    check("رسالة مفيدة", "assignboard" in msg, msg)

    plus.create_assignment(3, 1, 5)
    plus.create_assignment(2, 1, 3, due=(plus.today() + dt.timedelta(days=3)).isoformat())

    a, err = plus.assign_at("1")
    check("رقم ١ = الأحدث", a is not None and int(a["level"]) == 2, a)
    a2, _ = plus.assign_at("2")
    check("رقم ٢ = الأقدم", a2 is not None and int(a2["level"]) == 3, a2)

    # ---------- ٢) تغيير الموعد
    target = (plus.today() + dt.timedelta(days=10)).isoformat()
    ok, msg = plus.assign_due("1", target)
    check("تغيير الموعد نجح", ok is True, msg)
    check("الرسالة فيها التاريخ", target in msg, msg)
    check("الرسالة فيها فاضل", "فاضل" in msg, msg)
    rows = plus.list_assignments(active_only=False)
    check("الموعد اتسجل", str(rows[0]["due"]) == target, rows[0]["due"])
    check("الواجب التاني ما اتلمسش",
          str(rows[1]["due"] or "") == "", rows[1]["due"])

    # ---------- ٣) شيل الموعد
    ok, msg = plus.assign_due("1", "off")
    check("شيل الموعد نجح", ok is True, msg)
    rows = plus.list_assignments(active_only=False)
    check("الموعد اتشال", str(rows[0]["due"] or "") == "", rows[0]["due"])

    # ---------- ٤) موعد غلط
    ok, msg = plus.assign_due("1", "بكرة")
    check("موعد غلط مرفوض", ok is False, msg)
    check("رسالة فيها الشكل الصح", "2027-01-05" in msg, msg)
    ok, msg = plus.assign_due("1", "")
    check("من غير موعد مرفوض", ok is False, msg)
    ok, msg = plus.assign_due("x", target)
    check("رقم مش رقم مرفوض", ok is False, msg)

    # ---------- ٥) المسح بتأكيد
    ok, msg = plus.assign_del("1", "")
    check("المسح من غير تأكيد مرفوض", ok is False, msg)
    check("الرسالة بتطلب تأكيد", "تأكيد" in msg, msg)
    check("لسه واجبين", len(plus.list_assignments(active_only=False)) == 2,
          len(plus.list_assignments(active_only=False)))

    ok, msg = plus.assign_del("1", "تأكيد")
    check("المسح بالtaأكيد نجح", ok is True, msg)
    rows = plus.list_assignments(active_only=False)
    check("بقى واجب واحد", len(rows) == 1, len(rows))
    check("اللي اتمسح هو الأحدث", int(rows[0]["level"]) == 3, rows[0])

    ok, msg = plus.assign_del("5", "تأكيد")
    check("رقم كبير مرفوض", ok is False, msg)

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
