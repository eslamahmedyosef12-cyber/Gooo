#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: ورقة قبل الامتحان /examday + مسح ملاحظة درس /lessonnotedel (كوريو).

    python tests/examday_lessonnotedel_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-ed-")
os.environ["DB_PATH"] = str(Path(TMP) / "ed.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 218001


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def add_mistake(uid, lv, qidx, hits=1, mastered=0):
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
               "VALUES(?,?,?,?,?,?)",
               (uid, lv, qidx, hits, mastered, plus.now().strftime("%Y-%m-%d %H:%M:%S")))


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "ياسمين٨", "أولى ثانوي", "معهد", "01000000001")
    db.touch_student(U, "ياسمين٨", "ياسمين٨")

    # ---------- examday
    txt = plus.exam_day_text(U, "abc")
    check("مستوى مش رقم", "/examday" in txt, txt[:120])
    txt = plus.exam_day_text(U, "999")
    check("مستوى بره المدى", "المستوى لازم" in txt, txt[:120])

    txt = plus.exam_day_text(U, "2")
    check("مستوى نضيف", "مفيش حاجة متأخرة" in txt, txt[:400])
    check("فيه drill", "/drill 2" in txt, txt[:400])

    add_mistake(U, 2, 1, hits=3)
    add_mistake(U, 2, 2, hits=1)
    add_mistake(U, 2, 3, hits=1, mastered=1)
    plus.set_mistake_note(U, "2", "1", "نسيت الترتيب")
    plus.set_lesson_note(U, "2", "1", "راجع المثال")
    plus.set_mock_target(U, "80")
    db.save_exam(U, "mock", 6, 10)

    d = plus.exam_day(U, 2)
    check("أخطاء مفتوحة ٢", d["open"] == 2, d)
    check("واحدة عليها ملاحظة", d["notes"] == 1, d)
    check("ملاحظة درس واحدة", d["lesson_notes"] == 1, d)
    check("أفضل محاكاة ٦٠", d["mock"] == 60, d)
    check("الهدف ٨٠", d["target"] == 80, d)

    txt = plus.exam_day_text(U, "2")
    check("النص فيه الأخطاء", "أخطاء مفتوحة" in txt, txt[:400])
    check("النص فيه الهدف", "80" in txt, txt[:400])
    check("النص فيه mistakesheet", "/mistakesheet 2" in txt, txt[:500])
    check("النص فيه lessonnotesheet", "/lessonnotesheet 2" in txt, txt[:500])
    check("النص فيه فاضل نقطة", "فاضل" in txt and "20" in txt, txt[:600])

    # ---------- مسح ملاحظة درس
    ok, msg = plus.del_lesson_note(U, "x", "1")
    check("مستوى مش رقم", ok is False, msg)
    ok, msg = plus.del_lesson_note(U, "2", "5")
    check("مفيش ملاحظة", ok is False and "مفيش ملاحظة" in msg, msg)
    ok, msg = plus.del_lesson_note(U, "2", "1")
    check("اتشالت", ok is True, msg)
    check("مفيش ملاحظات لسه", plus.lesson_note_rows(U) == [], plus.lesson_note_rows(U))
    check("الورقة بقت فاضية", "مفيش ملاحظات" in plus.lesson_notes_sheet_text(U, "2"),
          plus.lesson_notes_sheet_text(U, "2")[:200])
    d = plus.exam_day(U, 2)
    check("examday حسّ بالمسح", d["lesson_notes"] == 0, d)

    # ---------- الأوامر متسجلة
    src = (ROOT / "plus.py").read_text(encoding="utf-8")
    check("أمر /examday متسجل", 'CommandHandler("examday"' in src)
    check("أمر /lessonnotedel متسجل", 'CommandHandler("lessonnotedel"' in src)
    check("الأوامر في المساعدة", "/examday" in src and "/lessonnotedel" in src)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات ورقة الامتحان ومسح ملاحظة الدرس ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
