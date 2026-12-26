#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: مواعيد امتحانات المستويات /examdate + قفل الحضور التلقائي (كوريو).

    python tests/examdate_attendauto_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-ea-")
os.environ["DB_PATH"] = str(Path(TMP) / "ea.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B = 228001, 228002


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "ياسمين١٨"), (B, "عمر١٨")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "0100000000%d" % (uid % 10))
        db.touch_student(uid, name, name)

    # ---------- examdate
    check("مفيش مواعيد", plus.level_exams(A) == [], plus.level_exams(A))
    check("نص فاضي", "مفيش مواعيد" in plus.level_exams_text(A),
          plus.level_exams_text(A)[:200])

    ok, msg = plus.set_level_exam(A, "x", "2027-01-10")
    check("مستوى مش رقم", ok is False, msg)
    ok, msg = plus.set_level_exam(A, "999", "2027-01-10")
    check("مستوى بره المدى", ok is False, msg)
    ok, msg = plus.set_level_exam(A, "3", "abc")
    check("تاريخ غلط", ok is False and "2027" in msg, msg)
    ok, msg = plus.set_level_exam(A, "3", "clear")
    check("مفيش موعد يتشال", ok is False and "مفيش موعد" in msg, msg)

    d1 = (plus.today() + dt.timedelta(days=5)).isoformat()
    d2 = (plus.today() + dt.timedelta(days=12)).isoformat()
    ok, msg = plus.set_level_exam(A, "3", d1)
    check("اتحدد", ok is True and "فاضل" in msg, msg)
    plus.set_level_exam(A, "5", d2)
    rows = plus.level_exams(A)
    check("موعدين", len(rows) == 2, rows)
    check("الأقرب الأول", rows[0]["lv"] == 3 and rows[0]["days"] == 5, rows)
    check("التاني بعده", rows[1]["lv"] == 5 and rows[1]["days"] == 12, rows)

    txt = plus.level_exams_text(A)
    check("النص فيه م٣", "م3" in txt, txt[:300])
    check("النص فيه الأقرب", "الأقرب" in txt, txt[:400])

    ok, msg = plus.set_level_exam(A, "3", "clear")
    rows = plus.level_exams(A)
    check("اتشال", ok is True and len(rows) == 1 and rows[0]["lv"] == 5, rows)

    # موعد فات
    plus.set_level_exam(A, "2", (plus.today() - dt.timedelta(days=3)).isoformat())
    rows = plus.level_exams(A)
    check("الفات في الآخر", rows[-1]["lv"] == 2 and rows[-1]["days"] == -3, rows)
    txt = plus.level_exams_text(A)
    check("النص بيقول فات", "فات" in txt, txt[:400])

    # ---------- attendauto
    check("مفيش حضور", plus.attend_auto_close() == [], plus.attend_auto_close())

    plus.attend_start("15")
    check("الحضور مفتوح ولسه وقته", plus.attend_auto_close() == [], "should be empty")
    st = plus.attend_state()
    check("لسه مفتوح", st["open"] == 1, st)

    plus.attend_save({"code": st["code"], "session": st["session"], "open": 1, "mins": 5,
                      "until": (plus.now() - dt.timedelta(minutes=2)).strftime(
                          "%Y-%m-%d %H:%M:%S")})
    closed = plus.attend_auto_close()
    check("اتقفل أوتوماتيك", len(closed) == 1, closed)
    check("النص بيقول أوتوماتيك", "أوتوماتيك" in closed[0][1], closed[0][1][:200])
    check("الحالة بقت مقفولة", (plus.attend_state() or {}).get("open") == 0,
          plus.attend_state())
    check("مش بيتقفل مرتين", plus.attend_auto_close() == [], plus.attend_auto_close())

    # ---------- الأوامر متسجلة
    src = (ROOT / "plus.py").read_text(encoding="utf-8")
    for cmd in ("examdate", "attendauto"):
        check("أمر /%s متسجل" % cmd, 'CommandHandler("%s"' % cmd in src)
    check("القفل التلقائي متوصل بالوظايف", "attend_auto_close()" in src)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات مواعيد الامتحانات والقفل التلقائي ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
