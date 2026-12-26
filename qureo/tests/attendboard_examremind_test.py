#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: ترتيب الحضور /attendboard + تنبيه الامتحان /examremind (كوريو).

    python tests/attendboard_examremind_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-ab-")
os.environ["DB_PATH"] = str(Path(TMP) / "ab.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B, C = 231001, 231002, 231003


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "ياسمين٢١"), (B, "عمر٢١"), (C, "سلمى٢١")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "0100000000%d" % (uid % 10))
        db.touch_student(uid, name, name)

    # ---------- attendboard
    d = plus.attend_board()
    check("مفيش حصص", d["total"] == 0, d)
    check("نص فاضي", "لسه مفيش حصص" in plus.attend_board_text(),
          plus.attend_board_text()[:200])

    plus._ensure_attend()
    for i, who in enumerate((A, A, B)):
        sess = "%s 09:0%d:00.00%d" % (plus.today(), i, i)
        plus._exec("INSERT OR REPLACE INTO px_attend(session,user_id,at) VALUES(?,?,?)",
                   (sess, who, sess))
    d = plus.attend_board()
    check("٣ حصص", d["total"] == 3, d)
    check("الأول A", d["rows"][0]["uid"] == A and d["rows"][0]["n"] == 2, d["rows"])
    check("نسبة A ٦٧", d["rows"][0]["pct"] == 67, d["rows"][0])
    check("C صفر", any(r["uid"] == C and r["n"] == 0 for r in d["all"]), d["all"])

    txt = plus.attend_board_text(B)
    check("النص فيه الميدالية", "🥇" in txt, txt[:300])
    check("النص فيه مكانك", "مكانك" in txt, txt[:400])
    check("مكان B التاني", "2" in txt, txt[:400])

    # ---------- examremind
    check("مقفول افتراضيًا", plus.exam_remind_on(A) is False, plus.exam_remind_on(A))
    txt = plus.exam_remind_text(A)
    check("النص بيقول مقفول", "مقفول" in txt, txt[:200])
    ok, msg = plus.set_exam_remind(A, "maybe")
    check("قيمة غلط", ok is False and "/examremind" in msg, msg)
    ok, msg = plus.set_exam_remind(A, "on")
    check("اتشغل", ok is True and plus.exam_remind_on(A) is True, msg)

    check("مفيش تنبيهات من غير موعد", plus.exam_reminder_targets() == [],
          plus.exam_reminder_targets())
    plus.set_level_exam(A, "3", (plus.today() + dt.timedelta(days=2)).isoformat())
    targets = plus.exam_reminder_targets()
    check("تنبيه واحد", len(targets) == 1 and targets[0][0] == A, targets)
    check("النص فيه فاضل", "فاضل" in targets[0][1], targets[0][1][:200])
    check("مش بيتبعت مرتين", plus.exam_reminder_targets() == [], plus.exam_reminder_targets())

    # طالب تاني مش مشغل
    plus.set_level_exam(B, "3", (plus.today() + dt.timedelta(days=1)).isoformat())
    check("B مش مشغل مفيش تنبيه", all(t[0] != B for t in plus.exam_reminder_targets()),
          plus.exam_reminder_targets())

    # بعيد مش بيتبعت
    plus.set_exam_remind(B, "on")
    plus.set_level_exam(B, "3", (plus.today() + dt.timedelta(days=10)).isoformat())
    check("البعيد مفيش تنبيه", all(t[0] != B for t in plus.exam_reminder_targets()),
          plus.exam_reminder_targets())

    ok, msg = plus.set_exam_remind(A, "off")
    check("اتقفل", ok is True and plus.exam_remind_on(A) is False, msg)

    # ---------- الأوامر متسجلة
    src = (ROOT / "plus.py").read_text(encoding="utf-8")
    for cmd in ("attendboard", "examremind"):
        check("أمر /%s متسجل" % cmd, 'CommandHandler("%s"' % cmd in src)
    check("التنبيه متوصل بالوظايف", "exam_reminder_targets()" in src)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات ترتيب الحضور وتنبيه الامتحان ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
