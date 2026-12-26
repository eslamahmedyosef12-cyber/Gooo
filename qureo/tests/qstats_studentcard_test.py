#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: إحصاء الأسئلة /qstats + كارت الطالب /studentcard (كوريو).

    python tests/qstats_studentcard_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-qs-")
os.environ["DB_PATH"] = str(Path(TMP) / "qs.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B = 223001, 223002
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
    for uid, name in ((A, "ياسمين١٣"), (B, "عمر١٣")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "0100000000%d" % (uid % 10))
        db.touch_student(uid, name, name)

    # ---------- qstats
    d = plus.question_stats()
    check("مفيش أسئلة", d["total"] == 0, d)
    check("نص فاضي", "مفيش أسئلة لسه" in plus.question_stats_text(),
          plus.question_stats_text()[:200])

    plus.ask_teacher(A, "سؤال أول")
    plus.ask_teacher(A, "سؤال تاني")
    plus.ask_teacher(B, "سؤال تالت")
    d = plus.question_stats()
    check("٣ أسئلة", d["total"] == 3, d)
    check("ولا واحد اترد", d["answered"] == 0 and d["open"] == 3, d)
    check("أقدم سؤال دلوقتي", d["wait_h"] == 0, d["wait_h"])
    check("أكتر اللي بيسألوا", d["askers"][0]["name"] == "ياسمين١٣" and d["askers"][0]["n"] == 2,
          d["askers"])

    qs = plus.open_questions()
    target, _ans = plus.answer_question(qs[0]["id"], "رد أول")
    check("رد اتسجل", target == A, target)
    d = plus.question_stats()
    check("واحد اترد", d["answered"] == 1 and d["open"] == 2, d)
    txt = plus.question_stats_text()
    check("النص فيه النسبة", "33%" in txt, txt[:300])
    check("النص فيه مستني", "2" in txt, txt[:300])

    # ---------- studentcard
    txt = plus.student_card_text("مش موجود")
    check("طالب مش موجود", "مش لاقي طالب" in txt, txt[:150])
    txt = plus.student_card_text("")
    check("من غير كلمة", "مش لاقي طالب" in txt, txt[:150])

    txt = plus.student_card_text("ياسمين")
    check("الكارت فيه الاسم", "ياسمين١٣" in txt, txt[:300])
    check("الكارت فيه الأسئلة", "أسئلة" in txt, txt[:400])
    check("الكارت فيه مستني", "مستني" in txt, txt[:500])

    txt = plus.student_card_text(str(B))
    check("بالـ id شغال", "عمر١٣" in txt, txt[:300])

    # حضور
    plus.attend_start("15")
    code = plus.attend_state()["code"]
    plus.attend_mark(A, code)
    plus.attend_close()
    txt = plus.student_card_text("ياسمين")
    check("الكارت فيه الحضور", "حضور" in txt, txt[:500])
    txt = plus.student_card_text("عمر")
    check("اللي غاب كارت بيقول", "حضور" in txt, txt[:500])

    # مراجعة
    plus._exec("INSERT OR REPLACE INTO lesson_progress(user_id,level,lesson,seen_at) "
               "VALUES(?,?,?,?)",
               (B, 1, 1, (plus.today() - __import__("datetime").timedelta(days=9)).isoformat()
                + " 10:00:00"))
    txt = plus.student_card_text("عمر")
    check("الكارت فيه مراجعة", "مراجعة" in txt, txt[:600])

    # ---------- الأوامر متسجلة
    src = (ROOT / "plus.py").read_text(encoding="utf-8")
    for cmd in ("qstats", "studentcard"):
        check("أمر /%s متسجل" % cmd, 'CommandHandler("%s"' % cmd in src)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات إحصاء الأسئلة وكارت الطالب ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
