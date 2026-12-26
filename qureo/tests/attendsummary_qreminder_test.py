#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: ملخص الحضور /attendsummary + تنبيه الأسئلة /qreminder (كوريو).

    python tests/attendsummary_qreminder_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-as-")
os.environ["DB_PATH"] = str(Path(TMP) / "as.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B = 224001, 224002
OWNER = 777


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "ياسمين١٤"), (B, "عمر١٤")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "0100000000%d" % (uid % 10))
        db.touch_student(uid, name, name)

    # ---------- attendsummary
    check("مفيش أسابيع", plus.attend_summary() == [], plus.attend_summary())
    check("نص فاضي", "لسه مفيش حضور" in plus.attend_summary_text(),
          plus.attend_summary_text()[:200])

    plus._ensure_attend()
    today = plus.today()
    for i, who in enumerate((A, B, A)):
        sess = "%s 10:0%d:00.001" % ((today - dt.timedelta(days=i)).isoformat(), i)
        plus._exec("INSERT OR REPLACE INTO px_attend(session,user_id,at) VALUES(?,?,?)",
                   (sess, who, sess))
    rows = plus.attend_summary()
    check("أسبوع واحد على الأقل", len(rows) >= 1, rows)
    total_sessions = sum(r["sessions"] for r in rows)
    check("٣ حصص", total_sessions == 3, rows)
    check("كل أسبوع فيه نسبة", all(0 <= r["pct"] <= 100 for r in rows), rows)
    txt = plus.attend_summary_text()
    check("النص فيه أسبوع", "أسبوع" in txt, txt[:300])
    check("النص فيه حصة", "حصة" in txt, txt[:300])

    # ---------- qreminder
    check("مفيش معلق", plus.questions_pending() == [], plus.questions_pending())
    check("نص فاضي", plus.questions_pending_text() == "", plus.questions_pending_text())

    plus.ask_teacher(A, "سؤال جديد دلوقتي")
    check("الجديد مش معلق لسه", plus.questions_pending() == [], plus.questions_pending())

    plus._ensure_questions()
    old_ts = (plus.now().replace(tzinfo=None) - dt.timedelta(hours=9)).strftime(
        "%Y-%m-%d %H:%M:%S")
    plus._exec("UPDATE px_questions SET at=? WHERE user_id=?", (old_ts, A))
    rows = plus.questions_pending()
    check("بقى معلق", len(rows) == 1, rows)
    check("الاسم صح", rows[0]["name"] == "ياسمين١٤", rows[0])
    txt = plus.questions_pending_text()
    check("النص فيه العدد", "1" in txt, txt[:200])
    check("النص فيه الأمر", "/answerq" in txt, txt[:300])

    qid = rows[0]["id"]
    plus.answer_question(qid, "رد")
    check("خلص بعد الرد", plus.questions_pending() == [], plus.questions_pending())
    check("نص فاضي بعد الرد", plus.questions_pending_text() == "", "should be empty")

    # ---------- الأوامر متسجلة
    src = (ROOT / "plus.py").read_text(encoding="utf-8")
    for cmd in ("attendsummary", "qreminder"):
        check("أمر /%s متسجل" % cmd, 'CommandHandler("%s"' % cmd in src)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات ملخص الحضور وتنبيه الأسئلة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
