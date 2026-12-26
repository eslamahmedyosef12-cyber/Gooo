#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: أسئلة الفصل بتغلط فيها /classconfused + أضعف مستويات طالب /studentdrill (كوريو).

    python tests/classconfused_studentdrill_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-cc-")
os.environ["DB_PATH"] = str(Path(TMP) / "cc.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 211801
B = 211802
C = 211803


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def qa(uid, level, qidx, correct):
    plus._exec("INSERT INTO quiz_answers(user_id,level,qidx,correct) VALUES(?,?,?,?)",
               (uid, level, qidx, correct))


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "سلمى٢"), (B, "مينا"), (C, "أميرة")):
        db.register_user(uid, name, "تانية ثانوي", "معهد", "0100000000%d" % (uid % 10))
        db.touch_student(uid, name, name)

    # ---------- أسئلة الفصل
    check("من غير إجابات", "مفيش سؤال عليه إجابات" in plus.class_confused_text(),
          plus.class_confused_text()[:200])

    # سؤال ١ في مستوى ١: كل الفصل غلط. سؤال ٢: كله صح.
    for uid in (A, B, C):
        qa(uid, 1, 1, 0)
        qa(uid, 1, 2, 1)
    qa(A, 1, 3, 1)

    rows = plus.class_confused(min_answers=3)
    check("سؤال واحد صعب", len(rows) == 1, rows)
    check("السؤال م١ س١", rows[0]["level"] == 1 and rows[0]["qidx"] == 1, rows[0])
    check("٠٪ صح", rows[0]["pct"] == 0, rows[0])
    check("٣ طلاب", rows[0]["n"] == 3, rows[0])

    txt = plus.class_confused_text()
    check("النص فيه السؤال", "سؤال 1" in txt, txt[:400])
    check("النص فيه اشرح", "اشرح" in txt, txt[:500])
    check("النص فيه studentdrill", "studentdrill" in txt, txt[:600])

    # ---------- أضعف مستويات طالب
    check("مادة مش موجودة", plus.student_drill(999999) is None, plus.student_drill(999999))
    check("نص مش رقم", "أرقام" in plus.student_drill_text("abc"), plus.student_drill_text("abc"))
    check("طالب مش موجود", "مفيش طالب مسجل" in plus.student_drill_text(999999),
          plus.student_drill_text(999999)[:200])

    qa(A, 2, 1, 0)
    qa(A, 2, 2, 0)
    qa(A, 2, 3, 1)
    plus._exec("INSERT INTO mistakes(user_id,level,qidx,hits,mastered) VALUES(?,?,?,?,0)",
               (A, 2, 1, 2))

    d = plus.student_drill(A)
    check("اسم الطالب", d["name"] == "سلمى٢", d["name"])
    check("مستويين", len(d["rows"]) == 2, d["rows"])
    check("مستوى ٢ أضعف", d["rows"][0]["level"] == 2, d["rows"][0])
    check("دقة مستوى ٢ = ٣٣", d["rows"][0]["pct"] == 33, d["rows"][0])
    check("خطأ مفتوح واحد", d["rows"][0]["mistakes"] == 1, d["rows"][0])
    check("مستوى ١ دقته ٦٧", d["rows"][1]["pct"] == 67, d["rows"][1])

    txt = plus.student_drill_text(A)
    check("النص فيه الاسم", "سلمى٢" in txt, txt[:300])
    check("النص فيه ابدأ معاه", "ابدأ معاه" in txt, txt[:500])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات أسئلة الفصل وأضعف مستويات الطالب ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
