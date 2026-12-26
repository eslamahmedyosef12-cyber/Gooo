#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: أسئلة للمشرف + ردودها + تصدير الملاحظات (كوريو).

    python tests/questions_notebook_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-qn-")
os.environ["DB_PATH"] = str(Path(TMP) / "qn.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B = 222001, 222002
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
    for uid, name in ((A, "ياسمين١٢"), (B, "عمر١٢")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "0100000000%d" % (uid % 10))
        db.touch_student(uid, name, name)

    # ---------- أسئلة
    ok, msg = plus.ask_teacher(A, "   ")
    check("سؤال فاضي مرفوض", ok is False and "/question" in msg, msg)
    check("مفيش أسئلة", plus.open_questions() == [], plus.open_questions())
    check("نص المشرف فاضي", "مفيش أسئلة مفتوحة" in plus.questions_text(),
          plus.questions_text()[:200])
    check("نص الطالب فاضي", "لسه ما سألتش" in plus.my_answers_text(A),
          plus.my_answers_text(A)[:200])

    ok, msg = plus.ask_teacher(A, "إزاي أحسب مساحة الدايرة؟")
    check("السؤال اتسجل", ok is True and "وصل" in msg, msg)
    ok, msg = plus.ask_teacher(B, "امتى الامتحان؟")
    check("سؤال تاني", ok is True, msg)

    rows = plus.open_questions()
    check("سؤالين مفتوحين", len(rows) == 2, rows)
    check("الأسماء متجيبة", rows[0]["name"] == "ياسمين١٢", rows[0])
    check("الترتيب بالأقدم", rows[0]["uid"] == A, rows)

    txt = plus.questions_text()
    check("النص فيه السؤال", "مساحة الدايرة" in txt, txt[:300])
    check("النص فيه رقم", "#%d" % rows[0]["id"] in txt, txt[:300])

    ok, msg = plus.answer_question("abc", "رد")
    check("رقم غلط", ok is None and "رقم السؤال" in msg, msg)
    ok, msg = plus.answer_question(rows[0]["id"], "  ")
    check("رد فاضي مرفوض", ok is None and "اكتب الرد" in msg, msg)
    ok, msg = plus.answer_question(9999, "رد")
    check("سؤال مش موجود", ok is None and "مفيش سؤال" in msg, msg)

    target, payload = plus.answer_question(rows[0]["id"], "اضرب ٣.١٤ في نصف القطر تربيع")
    check("الرد اتحفظ", target == A, (target, payload))
    check("نص الرد رجع", "٣.١٤" in payload, payload)
    target2, payload2 = plus.answer_question(rows[0]["id"], "تاني")
    check("مش بيترد مرتين", target2 is None and "اتجاوب" in payload2, payload2)

    rows = plus.open_questions()
    check("سؤال واحد فاضل", len(rows) == 1 and rows[0]["uid"] == B, rows)
    txt = plus.my_answers_text(A)
    check("الطالب شايف الرد", "٣.١٤" in txt, txt[:300])
    txt = plus.my_answers_text(B)
    check("الطالب التاني مستني", "مستني" in txt, txt[:300])

    # حد ٥ أسئلة مفتوحة
    for i in range(4):
        plus.ask_teacher(A, "سؤال %d" % i)
    check("٤ أسئلة مفتوحة", len([r for r in plus.open_questions() if r["uid"] == A]) == 4,
          plus.open_questions())
    ok, msg = plus.ask_teacher(A, "سؤال خامس")
    check("الخامس لسه مسموح", ok is True, msg)
    ok, msg = plus.ask_teacher(A, "سؤال زيادة")
    check("الحد ٥ أسئلة", ok is False and "٥" in msg, msg)

    # ---------- تصدير الملاحظات
    plus.set_lesson_note(A, "1", "1", "راجع المثال الأول")
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
               "VALUES(?,?,?,?,?,?)", (A, 2, 1, 1, 0, "2026-12-26 09:00:00"))
    plus.set_mistake_note(A, "2", "1", "نسيت الترتيب")
    data = plus.notes_export(A)
    text = data.decode("utf-8")
    check("الملف فيه اسم الطالب", "ياسمين١٢" in text, text[:200])
    check("الملف فيه ملاحظة الدرس", "راجع المثال الأول" in text, text[:400])
    check("الملف فيه ملاحظة الغلطة", "نسيت الترتيب" in text, text[:400])
    check("الملف UTF-8", isinstance(data, bytes), type(data))

    # ---------- الأوامر متسجلة
    src = (ROOT / "plus.py").read_text(encoding="utf-8")
    for cmd in ("question", "questions", "answerq", "myanswers", "notebook"):
        check("أمر /%s متسجل" % cmd, 'CommandHandler("%s"' % cmd in src)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الأسئلة وتصدير الملاحظات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
