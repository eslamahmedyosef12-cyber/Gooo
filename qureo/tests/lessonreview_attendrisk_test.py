#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: مراجعة الدروس /lessonreview + متابعة الحضور /attendrisk (كوريو).

    python tests/lessonreview_attendrisk_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-lr-")
os.environ["DB_PATH"] = str(Path(TMP) / "lr.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B = 221001, 221002
OWNER = 777


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def seen(uid, lv, ls, days_ago):
    when = (plus.today() - __import__("datetime").timedelta(days=days_ago)).isoformat()
    plus._exec("INSERT OR REPLACE INTO lesson_progress(user_id,level,lesson,seen_at) "
               "VALUES(?,?,?,?)", (uid, lv, ls, when + " 10:00:00"))


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "ياسمين١١"), (B, "عمر١١")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "0100000000%d" % (uid % 10))
        db.touch_student(uid, name, name)

    # ---------- lessonreview
    check("مفيش دروس", plus.lesson_review_due(A) == [], plus.lesson_review_due(A))
    check("نص فاضي", "مفيش دروس مستحقة" in plus.lesson_review_text(A),
          plus.lesson_review_text(A)[:200])

    seen(A, 1, 1, 10)   # مستحق (٣ أيام)
    seen(A, 2, 1, 1)    # لسه بدري
    rows = plus.lesson_review_due(A)
    check("درس واحد مستحق", len(rows) == 1, rows)
    check("المستوى والدرس صح", (rows[0]["lv"], rows[0]["lesson"]) == (1, 1), rows[0])
    check("فات ٧ أيام", rows[0]["days"] == 7, rows[0])

    txt = plus.lesson_review_text(A)
    check("النص فيه الدرس", "م1" in txt, txt[:300])
    check("النص فيه الأمر", "/lessonreview done 1 1" in txt, txt[:400])

    ok, msg = plus.lesson_review_done(A, "x", "1")
    check("مدخلات غلط", ok is False, msg)
    ok, msg = plus.lesson_review_done(A, "5", "1")
    check("درس مش مفتوح", ok is False and "مش من الدروس" in msg, msg)

    ok, msg = plus.lesson_review_done(A, "1", "1")
    check("اتعلمت مراجعة", ok is True and "7" in msg, msg)
    rows = plus.lesson_review_due(A)
    check("خرج من المستحق", all((r["lv"], r["lesson"]) != (1, 1) for r in rows), rows)

    # بعد ٤ مراجعات يخرج نهائيًا
    for _ in range(3):
        plus.lesson_review_done(A, "1", "1")
    plus._exec("UPDATE px_lesson_rev SET last=? WHERE user_id=? AND level=1 AND lesson=1",
               ((plus.today() - __import__("datetime").timedelta(days=40)).isoformat(), A))
    rows = plus.lesson_review_due(A)
    check("خلص المراجعات", all((r["lv"], r["lesson"]) != (1, 1) for r in rows), rows)

    # ---------- attendrisk
    check("من غير حصص", "مفيش حصص" in plus.attend_risk_text(), plus.attend_risk_text()[:200])

    plus.attend_start("15")
    code = plus.attend_state()["code"]
    plus.attend_mark(A, code)
    plus.attend_close()
    d = plus.attend_risk()
    check("حصة واحدة مسجلة", d["total"] == 1, d)
    check("الغايب في القائمة", [r["name"] for r in d["rows"]] == ["عمر١١"], d["rows"])
    check("نسبته ٠", d["rows"][0]["pct"] == 0, d["rows"])

    txt = plus.attend_risk_text()
    check("النص فيه الاسم", "عمر١١" in txt, txt[:300])
    check("النص فيه النسبة", "70" in txt, txt[:300])
    check("اللي حضر مش في القائمة", "ياسمين١١" not in txt, txt[:400])

    plus.attend_start("15")
    code = plus.attend_state()["code"]
    plus.attend_mark(B, code)
    plus.attend_close()
    d = plus.attend_risk()
    check("الكل ٥٠٪", len(d["rows"]) == 2, d["rows"])
    txt = plus.attend_risk_text(60)
    check("بعتبة ٦٠ برضه تحت", "عمر١١" in txt, txt[:300])

    # ---------- الأوامر متسجلة
    src = (ROOT / "plus.py").read_text(encoding="utf-8")
    for cmd in ("lessonreview", "attendrisk"):
        check("أمر /%s متسجل" % cmd, 'CommandHandler("%s"' % cmd in src)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات مراجعة الدروس ومتابعة الحضور ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
