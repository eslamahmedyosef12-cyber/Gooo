#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: ملاحظات على التمارين /exnote و /exnotes و /exnotedel (كوريو).

    python tests/exnotes_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-en-")
os.environ["DB_PATH"] = str(Path(TMP) / "en.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 398501


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "ريم٢٩", "أولى ثانوي", "معهد", "01000000025")
    db.touch_student(A, "ريم٢٩", "ريم٢٩")

    # ---------- كتابة
    ok, msg = plus.set_ex_note(A, 3, 2, 1, "")
    check("نص فاضي", ok is False and "اكتب الملاحظة" in msg, msg)
    ok, msg = plus.set_ex_note(A, "x", 2, 1, "نص")
    check("مدخلات غلط", ok is False and "المستوى والدرس" in msg, msg)
    ok, msg = plus.set_ex_note(A, 0, 2, 1, "نص")
    check("صفر", ok is False and "من ١" in msg, msg)

    ok, msg = plus.set_ex_note(A, 3, 2, 1, "  راجع الخطوة ٢  ")
    check("اتكتبت", ok is True and "تمرين #1" in msg, msg)
    check("مسافات متنضفة", "راجع الخطوة ٢" in msg, msg)

    rows = plus.ex_notes_rows(A)
    check("صف واحد", len(rows) == 1, rows)
    check("النص متخزن", rows[0]["note"] == "راجع الخطوة ٢", rows[0])
    check("المستوى والدرس", (rows[0]["level"], rows[0]["lesson"], rows[0]["ex"]) == (3, 2, 1), rows[0])

    # تحديث نفس التمرين
    ok, msg = plus.set_ex_note(A, 3, 2, 1, "نص تاني")
    rows = plus.ex_notes_rows(A)
    check("مش بيتكرر", len(rows) == 1 and rows[0]["note"] == "نص تاني", rows)

    plus.set_ex_note(A, 3, 5, 3, "سؤال ٣ صعب")
    plus.set_ex_note(A, 4, 1, 2, "تاني مستوى")

    # ---------- العرض
    txt = plus.ex_notes_text(A)
    check("عنوان", "ملاحظاتك على التمارين" in txt, txt[:150])
    check("فيه العدد", "3</b> ملاحظة" in txt, txt[:200])
    check("فيه الملاحظة", "سؤال ٣ صعب" in txt, txt[:500])
    check("فيه المستوى التاني", "تاني مستوى" in txt, txt[:600])

    txt3 = plus.ex_notes_text(A, 3)
    check("لمستوى واحد", "المستوى 3" in txt3, txt3[:120])
    check("مش فيه التاني", "تاني مستوى" not in txt3, txt3[:400])
    check("فيه اتنين", txt3.count("•") == 2, txt3.count("•"))

    txt9 = plus.ex_notes_text(A, 9)
    check("مستوى فاضي", "مفيش ملاحظات" in txt9, txt9[:150])

    # ---------- المسح
    ok, msg = plus.del_ex_note(A, 3, 2, 9)
    check("مفيش ملاحظة", ok is False and "مفيش ملاحظة" in msg, msg)
    ok, msg = plus.del_ex_note(A, 3, 2, 1)
    check("اتشالت", ok is True and "اتشالت" in msg, msg)
    check("فاضل اتنين", len(plus.ex_notes_rows(A)) == 2, plus.ex_notes_rows(A))

    # ---------- الدليل
    h = plus.help_lines()
    check("الدليل فيه exnote", "/exnote" in h, "")
    check("الدليل فيه exnotes", "/exnotes" in h, "")
    check("الدليل فيه exnotedel", "/exnotedel" in h, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات ملاحظات التمارين ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
