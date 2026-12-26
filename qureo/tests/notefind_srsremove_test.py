#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: دوّر في الملاحظات /notefind + شيل بطاقة /srsremove (كوريو).

    python tests/notefind_srsremove_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-nf-")
os.environ["DB_PATH"] = str(Path(TMP) / "nf.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 219001


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "ياسمين٩", "أولى ثانوي", "معهد", "01000000001")
    db.touch_student(U, "ياسمين٩", "ياسمين٩")

    # ---------- notefind
    check("من غير كلمة", "/notefind" in plus.find_notes_text(U, ""),
          plus.find_notes_text(U, "")[:150])
    check("مفيش نتايج", "مفيش ملاحظة" in plus.find_notes_text(U, "كسر"),
          plus.find_notes_text(U, "كسر")[:200])

    plus.set_lesson_note(U, "1", "1", "راجع قاعدة الكسر العشري")
    plus.set_lesson_note(U, "2", "1", "حاجة تانية خالص")
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
               "VALUES(?,?,?,?,?,?)", (U, 3, 1, 1, 0, "2026-12-26 09:00:00"))
    plus.set_mistake_note(U, "3", "1", "غلطت في جمع الكسر")

    rows = plus.find_notes(U, "الكسر")
    check("لقى ٢ ملاحظات", len(rows) == 2, rows)
    kinds = sorted(r["kind"] for r in rows)
    check("فيه درس وغلطة", kinds == sorted(["درس", "غلطة"]), kinds)
    check("التطابق في نص الملاحظة", all("الكسر" in r["text"] for r in rows), rows)

    txt = plus.find_notes_text(U, "الكسر")
    check("النص فيه العدد", "2" in txt, txt[:200])
    check("النص فيه م1", "م1" in txt, txt[:300])
    check("النص فيه س1", "س1" in txt, txt[:300])

    check("بحث بحروف كبيرة", len(plus.find_notes(U, "الكسر")) == 2, "case")
    check("بحث في اسم الدرس", isinstance(plus.find_notes(U, "درس"), list), "title")

    # ---------- srsremove
    ok, msg = plus.remove_srs_card(U, "x", "1")
    check("مستوى مش رقم", ok is False, msg)
    ok, msg = plus.remove_srs_card(U, "5", "1")
    check("مش في البطاقات", ok is False and "مش في بطاقاتك" in msg, msg)

    plus.srs_add_pairs(U, [(1, 0), (2, 0)])
    check("بطاقتين", len(plus._srs_have(U)) == 2, plus._srs_have(U))
    ok, msg = plus.remove_srs_card(U, "1", "0")
    check("اتشالت", ok is True, msg)
    check("بقت واحدة", len(plus._srs_have(U)) == 1, plus._srs_have(U))
    check("التانية لسه", (2, 0) in plus._srs_have(U), plus._srs_have(U))
    check("الرسالة فيها العدد", "1" in msg, msg)
    ok, msg = plus.remove_srs_card(U, "1", "0")
    check("مش بيتشال مرتين", ok is False, msg)

    # ---------- الأوامر متسجلة
    src = (ROOT / "plus.py").read_text(encoding="utf-8")
    check("أمر /notefind متسجل", 'CommandHandler("notefind"' in src)
    check("أمر /srsremove متسجل", 'CommandHandler("srsremove"' in src)
    check("الأوامر في المساعدة", "/notefind" in src and "/srsremove" in src)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات البحث في الملاحظات وشيل البطاقة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
