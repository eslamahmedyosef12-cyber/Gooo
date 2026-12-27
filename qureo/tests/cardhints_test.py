#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: تلميحات البطاقات /cardhint و /cardhints (كوريو).

    python tests/cardhints_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-ch-")
os.environ["DB_PATH"] = str(Path(TMP) / "ch.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 399701


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "هنا٤٤", "أولى ثانوي", "معهد", "01000000037")
    db.touch_student(A, "هنا٤٤", "هنا٤٤")

    # ---------- تحقق المدخلات
    ok, msg = plus.set_card_hint(A, 3, 5, "")
    check("نص فاضي", ok is False and "اكتب التلميح" in msg, msg)
    ok, msg = plus.set_card_hint(A, "x", 5, "نص")
    check("مدخلات غلط", ok is False and "المستوى ورقم السؤال" in msg, msg)
    ok, msg = plus.set_card_hint(A, 99, 500, "نص")
    check("سؤال مش موجود", ok is False and "مفيش سؤال" in msg, msg)

    check("مفيش تلميح", plus.card_hint(A, 1, 0) == "", plus.card_hint(A, 1, 0))

    ok, msg = plus.set_card_hint(A, 1, 0, "  افتكر   القاعدة  ")
    check("اتسجل", ok is True and "اتسجل" in msg, msg)
    check("مسافات متنضفة", plus.card_hint(A, 1, 0) == "افتكر القاعدة", plus.card_hint(A, 1, 0))

    # بيظهر في البطاقة
    plus._exec("INSERT OR REPLACE INTO px_srs(user_id, level, qidx, due, last) "
               "VALUES(?,?,?,?,?)", (A, 1, 0, plus.today().isoformat(), ""))
    text, _kb = plus.srs_card(A)
    check("فيه التلميح في البطاقة", "تلميحك" in text and "افتكر القاعدة" in text, text[:400])

    # نفس البطاقة من غير تلميح
    plus._exec("DELETE FROM px_card_hints WHERE user_id=?", (A,))
    text2, _kb = plus.srs_card(A)
    check("من غير تلميح", "تلميحك" not in text2, text2[:300])
    plus.set_card_hint(A, 1, 0, "افتكر القاعدة")

    # ---------- القايمة
    txt = plus.card_hints_text(A)
    check("عنوان", "تلميحاتك على البطاقات" in txt, txt[:150])
    check("فيه العدد", "1</b> تلميح" in txt, txt[:200])
    check("فيه النص", "افتكر القاعدة" in txt, txt[:400])

    # ---------- المسح
    ok, msg = plus.set_card_hint(A, 1, 0, "-")
    check("اتشال", ok is True and "اتشال" in msg, msg)
    check("مفيش تلميح", plus.card_hint(A, 1, 0) == "", plus.card_hint(A, 1, 0))
    ok, msg = plus.set_card_hint(A, 1, 0, "-")
    check("مفيش حاجة تتشال", ok is False and "أصلاً" in msg, msg)

    txt = plus.card_hints_text(A)
    check("قايمة فاضية", "مفيش تلميحات" in txt, txt[:150])

    h = plus.help_lines()
    check("الدليل فيه cardhint", "/cardhint" in h, "")
    check("الدليل فيه cardhints", "/cardhints" in h, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات تلميحات-البطاقات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
