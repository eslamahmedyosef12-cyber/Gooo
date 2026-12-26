#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: ملاحظة على الدرس /lessonnote + ورقة ملاحظات مستوى /lessonnotesheet (كوريو).

    python tests/lessonnote_sheet_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-ln-")
os.environ["DB_PATH"] = str(Path(TMP) / "ln.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 216001


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "ياسمين٦", "أولى ثانوي", "معهد", "01000000001")
    db.touch_student(U, "ياسمين٦", "ياسمين٦")

    check("من غير ملاحظات", "لسه مفيش ملاحظات" in plus.lessonnotes_text(U),
          plus.lessonnotes_text(U)[:200])

    ok, msg = plus.set_lesson_note(U, "x", "1", "ملاحظة")
    check("مستوى مش رقم", ok is False, msg)
    ok, msg = plus.set_lesson_note(U, "0", "1", "ملاحظة")
    check("مستوى بره المدى", ok is False, msg)
    ok, msg = plus.set_lesson_note(U, "1", "999", "ملاحظة")
    check("درس مش موجود", ok is False and "مفيش درس" in msg, msg)
    ok, msg = plus.set_lesson_note(U, "1", "1", "   ")
    check("ملاحظة فاضية مرفوضة", ok is False, msg)

    ok, msg = plus.set_lesson_note(U, "1", "1", "راجع المثال التاني")
    check("الملاحظة اتسجلت", ok is True, msg)
    check("الرسالة فيها اسم الدرس", "م1" in msg, msg)

    rows = plus.lesson_note_rows(U)
    check("ملاحظة واحدة", len(rows) == 1, rows)
    check("نص الملاحظة صح", rows[0]["note"] == "راجع المثال التاني", rows[0])
    check("اسم الدرس متجاب", bool(rows[0]["title"]), rows[0])

    ok, msg = plus.set_lesson_note(U, "1", "1", "راجع المثال التاني والثالث")
    rows = plus.lesson_note_rows(U)
    check("التحديث مش بيضيف سطر", ok is True and len(rows) == 1, rows)
    check("النص اتحدّث", rows[0]["note"] == "راجع المثال التاني والثالث", rows[0])

    ok, msg = plus.set_lesson_note(U, "3", "2", "القاعدة المهمة")
    check("ملاحظة مستوى تاني", ok is True, msg)
    rows = plus.lesson_note_rows(U)
    check("بقت ملاحظتين", len(rows) == 2, rows)
    check("الترتيب بالمستوى", rows[0]["lv"] == 1 and rows[1]["lv"] == 3, rows)

    txt = plus.lessonnotes_text(U)
    check("النص فيه الملاحظتين", "راجع المثال" in txt and "القاعدة المهمة" in txt, txt[:400])
    check("النص فيه العدد", "2" in txt, txt[:200])

    # ---------- ورقة المستوى
    txt = plus.lesson_notes_sheet_text(U, "abc")
    check("مستوى غلط", "/lessonnotesheet" in txt, txt[:150])
    txt = plus.lesson_notes_sheet_text(U, "7")
    check("مفيش ملاحظات في المستوى", "مفيش ملاحظات" in txt, txt[:200])
    txt = plus.lesson_notes_sheet_text(U, "1")
    check("ورقة م1 فيها الملاحظة", "راجع المثال" in txt, txt[:300])
    check("ورقة م1 مافيهاش ملاحظة م3", "القاعدة المهمة" not in txt, txt[:400])
    check("ورقة م1 فيها drill", "/drill 1" in txt, txt[:400])

    # ---------- الأوامر متسجلة
    src = (ROOT / "plus.py").read_text(encoding="utf-8")
    check("أمر /lessonnote متسجل", 'CommandHandler("lessonnote"' in src)
    check("أمر /lessonnotesheet متسجل", 'CommandHandler("lessonnotesheet"' in src)
    check("الأوامر في المساعدة", "/lessonnote" in src and "/lessonnotesheet" in src)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات ملاحظات الدروس ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
