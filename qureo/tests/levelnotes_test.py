#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: كل ملاحظات المستوى /levelnotes (كوريو).

    python tests/levelnotes_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-ln-")
os.environ["DB_PATH"] = str(Path(TMP) / "ln2.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 399801


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "مي٤٥", "أولى ثانوي", "معهد", "01000000038")
    db.touch_student(A, "مي٤٥", "مي٤٥")

    txt = plus.level_notes_text(A, 3)
    check("مستوى فاضي", "مفيش ملاحظات في المستوى" in txt, txt[:200])
    check("مستوى غلط", "رقم المستوى" in plus.level_notes_text(A, "x"), "")
    check("بره المدى", "من ١" in plus.level_notes_text(A, 99), "")

    plus._ensure_lesson_notes()
    plus._exec("INSERT OR REPLACE INTO px_lesson_notes(user_id, level, lesson, note) "
               "VALUES(?,?,?,?)", (A, 3, 2, "راجع المثال التاني"))
    plus.set_ex_note(A, 3, 4, 1, "تمرين النسبة صعب")
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered) "
               "VALUES(?,?,?,?,?)", (A, 3, 6, 2, 0))
    plus.set_mistake_reason(A, 3, 6, "نسيان")
    plus._ensure_mistake_note_col()
    plus._exec("UPDATE mistakes SET note=? WHERE user_id=? AND level=? AND qidx=?",
               ("راجع الخطوة ٢", A, 3, 6))
    # ملاحظة في مستوى تاني
    plus._exec("INSERT OR REPLACE INTO px_lesson_notes(user_id, level, lesson, note) "
               "VALUES(?,?,?,?)", (A, 4, 1, "مستوى تاني"))

    txt = plus.level_notes_text(A, 3)
    check("عنوان", "ملاحظات المستوى 3" in txt, txt[:150])
    check("فيه ملاحظات دروس", "ملاحظات دروس (1)" in txt, txt[:300])
    check("فيه نص الدرس", "راجع المثال التاني" in txt, txt[:400])
    check("فيه ملاحظات تمارين", "ملاحظات تمارين (1)" in txt, txt[:500])
    check("فيه نص التمرين", "تمرين النسبة صعب" in txt, txt[:600])
    check("فيه الأخطاء", "أخطاء عليها ملاحظات (1)" in txt, txt[:700])
    check("فيه السبب", "نسيان" in txt, txt[:800])
    check("فيه ملاحظة الغلطة", "راجع الخطوة ٢" in txt, txt[:900])
    check("مش فيه مستوى تاني", "مستوى تاني" not in txt, txt[:900])
    check("فيه التلميح", "/examday 3" in txt, txt[-300:])

    txt4 = plus.level_notes_text(A, 4)
    check("مستوى ٤", "مستوى تاني" in txt4 and "راجع المثال التاني" not in txt4, txt4[:400])

    h = plus.help_lines()
    check("الدليل فيه levelnotes", "/levelnotes" in h, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات كل-ملاحظات-المستوى ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
