#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /tell (رسالة لطالب) + /classremind (تذكير المتأخرين) — كوريو.

    python tests/tell_classremind_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-tcr-")
os.environ["DB_PATH"] = str(Path(TMP) / "tcr.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 350501
B = 350502
C = 350503


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "يوسف"), (B, "مريم"), (C, "كريم")):
        db.register_user(uid, name, "تالتة ثانوي", "معهد", "0100000000%d" % (uid % 10))
        db.touch_student(uid, name, name)

    # ---------- ١) نص الرسالة
    body, err = plus.tell_body("")
    check("نص فاضي مرفوض", body is None, err)
    check("الرسالة فيها مثال", "tell" in err, err)
    body, _ = plus.tell_body("  شغل   حلو   النهارده  ")
    check("المسافات اتظبطت", body == "شغل حلو النهارده", body)
    body, _ = plus.tell_body("ا" * 900)
    check("الطويل بيتقص", len(body) == 600, len(body))

    # ---------- ٢) رقم الواجب
    plus.create_assignment(3, 1, 5)
    a2, _ = plus.create_assignment(2, 1, 3)
    check("الواجب التاني اتكريت", a2 is not None, a2)
    a, err = plus.assignment_at("1")
    check("رقم ١ = الأحدث", a is not None and int(a["level"]) == 2, a)
    a, err = plus.assignment_at("9")
    check("رقم كبير مرفوض", a is None, err)
    a, err = plus.assignment_at("")
    check("من غير رقم مرفوض", a is None, err)

    # ---------- ٣) مين ورا في الواجب
    target = plus.list_assignments(active_only=False)[0]  # مستوى ٢ دروس ١-٣
    for i in (1, 2, 3):
        db.mark_lesson(B, 2, i)  # مريم خلّصت
    db.mark_lesson(C, 2, 1)      # كريم خلّص درس واحد
    behind = plus.assignment_behind(target)
    uids = [r["uid"] for r in behind]
    check("مريم مش في المتأخرين", B not in uids, uids)
    check("يوسف وكريم متأخرين", A in uids and C in uids, uids)
    y = [r for r in behind if r["uid"] == A][0]
    check("يوسف ٠/٣", y["done"] == 0 and y["total"] == 3, y)
    k = [r for r in behind if r["uid"] == C][0]
    check("كريم ١/٣", k["done"] == 1 and k["total"] == 3, k)
    check("الاسم موجود", y["name"] == "يوسف", y)

    # ---------- ٤) واجب خلصه الكل
    target2 = plus.list_assignments(active_only=False)[1]  # مستوى ٣ دروس ١-٥
    for uid in (A, B, C):
        for i in range(1, 6):
            db.mark_lesson(uid, 3, i)
    check("كل الطلاب خلّصوا", plus.assignment_behind(target2) == [],
          plus.assignment_behind(target2))

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
