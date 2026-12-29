#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examassign و /whatsnew في كوريو."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-as-")
os.environ["DB_PATH"] = str(Path(TMP) / "as.db")
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "900001"

import plus  # noqa: E402

FAILS = []


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    plus.db.init_db()
    plus.ensure()
    uid = 7971
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")

    txt = plus.exam_assign_text(uid)
    check("من غير امتحانات بيقول", "مفيش امتحانات" in txt, txt[:140])

    plus.set_level_exam(uid, 3, (plus.today() + dt.timedelta(days=5)).isoformat())
    txt = plus.exam_assign_text(uid)
    check("مفيش واجبات = تمام", "مفيش واجبات ناقصة" in txt, txt[:200])

    aid, msg = plus.create_assignment(3, 1, 3,
                                      due=(plus.today() + dt.timedelta(days=3)).isoformat())
    check("الواجب اتعمل", bool(aid), msg)
    plus.create_assignment(2, 1, 2)

    rows = plus.exam_assign(uid)
    r3 = [r for r in rows if r["lv"] == 3]
    check("فيه صف للمستوى 3", bool(r3), rows)
    if r3:
        check("الواجب ناقص", len(r3[0]["assign"]) == 1, r3[0])
        a = r3[0]["assign"][0]
        check("الدروس من 1 لـ 3", a["from"] == 1 and a["to"] == 3, a)
        check("فاضل 3 دروس", a["left"] == 3, a)
        check("فيه تاريخ تسليم", bool(a["due"]), a)

    txt = plus.exam_assign_text(uid)
    check("النص فيه الدروس", "دروس 1-3" in txt, txt[:300])
    check("النص فيه فاضل", "فاضل <b>3</b>" in txt, txt[:300])
    check("النص فيه أمر الدروس", "/lessons 3" in txt, txt[:400])

    txt = plus.whats_new_text()
    check("الجديد فيه أوامر", "/examwarm" in txt and "/examassign" in txt, txt[:200])

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات واجبات الامتحان والجديد ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
