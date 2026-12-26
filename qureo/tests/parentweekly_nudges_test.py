#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: تقرير الأهل الأسبوعي /parentweekly + تنبيه الغايبين (كوريو).

    python tests/parentweekly_nudges_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-pw-")
os.environ["DB_PATH"] = str(Path(TMP) / "pw.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B, C = 226001, 226002, 226003


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "ياسمين١٦"), (B, "عمر١٦"), (C, "سلمى١٦")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "0100000000%d" % (uid % 10))
        db.touch_student(uid, name, name)

    # ---------- parentweekly
    check("مقفول افتراضيًا", plus.parent_weekly_on(A) is False, plus.parent_weekly_on(A))
    txt = plus.parent_weekly_text(A)
    check("النص بيقول مقفول", "مقفول" in txt, txt[:200])
    check("النص فيه الأمر", "/parentweekly on" in txt, txt[:300])

    ok, msg = plus.set_parent_weekly(A, "maybe")
    check("قيمة غلط مرفوضة", ok is False and "/parentweekly" in msg, msg)
    ok, msg = plus.set_parent_weekly(A, "on")
    check("اتشغل", ok is True and plus.parent_weekly_on(A) is True, msg)
    txt = plus.parent_weekly_text(A)
    check("النص بيقول شغال", "شغال" in txt, txt[:300])

    targets = plus.parent_weekly_targets()
    check("تقرير واحد لـ A بس", [t[0] for t in targets] == [A], targets)
    check("نص التقرير فيه الاسم", "ياسمين١٦" in targets[0][1], targets[0][1][:200])

    plus.set_parent_weekly(B, "on")
    targets = plus.parent_weekly_targets()
    check("تقرير B بس", [t[0] for t in targets] == [B], targets)
    check("تقرير B فيه اسمه", "عمر١٦" in targets[0][1], targets[0][1][:200])
    check("مش بيتبعت مرتين", plus.parent_weekly_targets() == [], plus.parent_weekly_targets())

    ok, msg = plus.set_parent_weekly(B, "off")
    check("اتقفل", ok is True and plus.parent_weekly_on(B) is False, msg)

    # ---------- absent nudges
    plus.attend_start("15")
    session = plus.attend_state()["session"]
    code = plus.attend_state()["code"]
    plus.attend_mark(A, code)
    rows = plus.absent_nudges(session)
    check("تنبيه لـ ٢ غايبين", len(rows) == 2, rows)
    check("اللي حضر مش في التنبيه", all(r[0] != A for r in rows), rows)
    check("النص فيه غياب", "غايب" in rows[0][1], rows[0][1][:200])
    plus.attend_close()
    check("بعد القفل التنبيهات لسه", len(plus.absent_nudges(session)) == 2, "after close")
    check("حصة مش موجودة", plus.absent_nudges("2099-01-01 00:00:00.000") == [],
          plus.absent_nudges("2099-01-01 00:00:00.000"))

    # ---------- الأوامر متسجلة
    src = (ROOT / "plus.py").read_text(encoding="utf-8")
    check("أمر /parentweekly متسجل", 'CommandHandler("parentweekly"' in src)
    check("الوظيفة الأسبوعية بتبعت تقارير الأهل", "parent_weekly_targets()" in src)
    check("قفل الحضور بيبعت تنبيهات", "absent_nudges(session)" in src)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات تقرير الأهل وتنبيه الغايبين ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
