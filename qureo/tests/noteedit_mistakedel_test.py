#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: تعديل ملاحظة درس /noteedit + مسح غلطة /mistakedel (كوريو).

    python tests/noteedit_mistakedel_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-ne-")
os.environ["DB_PATH"] = str(Path(TMP) / "ne.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 398201


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def note_of(lv, ls):
    plus._ensure_lesson_notes()
    row = plus._one("SELECT note FROM px_lesson_notes WHERE user_id=? AND level=? AND lesson=?",
                    (A, lv, ls))
    return str(row["note"]) if row else ""


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "سلمى٢٤", "تانية ثانوي", "معهد", "01000000020")
    db.touch_student(A, "سلمى٢٤", "سلمى٢٤")

    # ---------- تعديل ملاحظة
    ok, msg = plus.edit_lesson_note(A, 3, 2, "نص")
    check("مفيش ملاحظة", ok is False and "مفيش ملاحظة" in msg, msg)
    ok, msg = plus.edit_lesson_note(A, "x", 2, "نص")
    check("مدخلات غلط", ok is False and "المستوى ورقم الدرس" in msg, msg)

    plus._ensure_lesson_notes()
    plus._exec("INSERT OR REPLACE INTO px_lesson_notes(user_id, level, lesson, note) "
               "VALUES(?,?,?,?)", (A, 3, 2, "الملاحظة القديمة"))
    ok, msg = plus.edit_lesson_note(A, 3, 2, "  راجع   المثال التاني ")
    check("اتعدلت", ok is True and "اتعدلت" in msg, msg)
    check("النص الجديد", note_of(3, 2) == "راجع المثال التاني", note_of(3, 2))
    check("بيوري القديم", "الملاحظة القديمة" in msg, msg)

    ok, msg = plus.edit_lesson_note(A, 3, 2, "   ")
    check("نص فاضي", ok is False and "اكتب الملاحظة الجديدة" in msg, msg)
    check("متغيرش", note_of(3, 2) == "راجع المثال التاني", note_of(3, 2))

    # بيبان في قايمة الملاحظات
    rows = plus.lesson_note_rows(A, lv=3)
    check("في القايمة", any(r["note"] == "راجع المثال التاني" for r in rows), rows)

    # ---------- مسح غلطة
    ok, msg = plus.delete_mistake(A, 3, 5)
    check("مفيش غلطة", ok is False and "مفيش غلطة" in msg, msg)
    ok, msg = plus.delete_mistake(A, 3, 0)
    check("رقم صفر", ok is False and "يبدأ من ١" in msg, msg)
    ok, msg = plus.delete_mistake(A, "x", 5)
    check("مدخلات غلط", ok is False and "المستوى ورقم السؤال" in msg, msg)

    plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered) "
               "VALUES(?,?,?,?,?)", (A, 3, 4, 3, 0))
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered) "
               "VALUES(?,?,?,?,?)", (A, 3, 7, 1, 0))
    ok, msg = plus.delete_mistake(A, 3, 5)
    check("اتشالت", ok is True and "اتشالت" in msg, msg)
    check("فاضل واحد", "1</b> غلطة" in msg, msg)
    left = plus._all("SELECT qidx FROM mistakes WHERE user_id=? AND level=?", (A, 3))
    check("الداتا", [int(r["qidx"]) for r in left] == [7], left)

    ok, msg = plus.delete_mistake(A, 3, 5)
    check("اتمسحت خلاص", ok is False and "مفيش غلطة" in msg, msg)

    # ---------- الدليل
    h = plus.help_lines()
    check("الدليل فيه noteedit", "/noteedit" in h, "")
    check("الدليل فيه mistakedel", "/mistakedel" in h, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات تعديل الملاحظة ومسح الغلطة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
