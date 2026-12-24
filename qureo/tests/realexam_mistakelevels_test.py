#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار درجة الامتحان الحقيقي /realexam وأخطاؤك لكل مستوى /mistakelevels (كوريو).

    python tests/realexam_mistakelevels_test.py
"""
import asyncio
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-re-")
os.environ["DB_PATH"] = str(Path(TMP) / "re.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B = 10031, 10032


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


async def run():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "أحمد"), (B, "منى")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "01000000000")
        db.touch_student(uid, name, name)

    # ---------- مفيش أخطاء لسه
    check("مفيش أخطاء", plus.mistakes_by_level(A) == [], plus.mistakes_by_level(A))
    text = plus.mistakes_level_text(A)
    check("النص بيقول تمام", "كل حاجة متظبطة" in text, text[:120])
    check("منى مفيش أخطاء", plus.mistakes_by_level(B) == [], plus.mistakes_by_level(B))

    # ---------- مفيش درجات حقيقية
    check("مفيش امتحانات", plus.real_exams(A) == [], plus.real_exams(A))
    text = plus.realexam_text(A)
    check("النص بيشرح", "مسجلتش" in text, text[:150])

    # ---------- إدخال غلط
    ok, msg = plus.real_exam_add(A, 2, 25, 20)
    check("درجة أكبر من المجموع مرفوضة", not ok, msg)
    ok, msg = plus.real_exam_add(A, 99, 10, 20)
    check("مستوى مش موجود مرفوض", not ok, msg)
    ok, msg = plus.real_exam_add(A, 2, "x", 20)
    check("درجة مش رقم مرفوضة", not ok, msg)

    # ---------- درجة صحيحة
    ok, msg = plus.real_exam_add(A, 2, 17, 20)
    check("الدرجة اتسجلت", ok, msg)
    rows = plus.real_exams(A)
    check("فيها امتحان واحد", len(rows) == 1 and int(rows[0]["level"]) == 2, rows)

    text = plus.realexam_text(A)
    check("النص فيه المستوى", "مستوى 2" in text, text[:300])
    check("النص فيه ٨٥", "85%" in text, text)
    check("النص فيه المتوسط", "متوسطك" in text, text)

    # ---------- مقارنة بالتمرين
    for _ in range(4):
        db.record_answer(A, 2, 0, True, "س")
    db.record_answer(A, 2, 1, False, "س")
    acc = plus.practice_accuracy(A, 2)
    check("دقة التمرين ٥٠ (أفضل إجابة محفوظة)", int(round(acc)) == 50, acc)
    text = plus.realexam_text(A)
    check("النص فيه دقة التمرين", "دقتك في التمرين" in text, text)

    # ---------- فرق كبير: تمرين ضعيف
    with db.connection() as c:
        c.execute("DELETE FROM quiz_answers WHERE user_id=?", (A,))
    for _ in range(4):
        db.record_answer(A, 2, 0, False, "س")
    text = plus.realexam_text(A)
    check("النص بيقول أحسن من تمرينك", "أحسن من تمرينك" in text, text)

    # ---------- أخطاء لكل مستوى
    with db.connection() as c:
        for lv, qidx in ((1, 0), (1, 1), (1, 2), (3, 0)):
            c.execute("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered) "
                      "VALUES(?,?,?,1,0)", (A, lv, qidx))
        c.execute("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered) "
                  "VALUES(?,2,0,1,1)", (A,))   # مقفول → مش بيتحسب

    rows = plus.mistakes_by_level(A)
    check("تلات مستويات", len(rows) == 3, rows)
    check("المستوى ١ الأول بـ٣", rows[0] == (1, 3), rows[0])
    check("المستوى ٣ في الآخر", rows[-1] == (3, 1), rows[-1])

    text = plus.mistakes_level_text(A)
    check("النص فيه مستوى ١", "مستوى 1" in text, text[:300])
    check("النص فيه ٣", "3" in text, text)
    check("النص فيه الإجمالي", "إجمالي الأخطاء" in text, text)
    check("النص فيه الأكتر", "أكتر مستوى" in text and "1" in text, text)
    check("النص فيه بار", "█" in text, text)

    # ---------- تلميذ تاني منفصل
    check("منى مفيش امتحانات", plus.real_exams(B) == [], plus.real_exams(B))

    # ---------- الأوامر
    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    check("الأمر /realexam متسجل", any(c and "realexam" in c for c in handlers), handlers)
    check("الأمر /mistakelevels متسجل",
          any(c and "mistakelevels" in c for c in handlers), handlers)

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الامتحان الحقيقي والأخطاء لكل مستوى ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
