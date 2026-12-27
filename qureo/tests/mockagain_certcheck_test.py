#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: إعادة المحاكاة /mockagain + فحص شهادة /certcheck (كوريو).

    python tests/mockagain_certcheck_test.py
"""
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-mc-")
os.environ["DB_PATH"] = str(Path(TMP) / "mc.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 398301
B = 398302


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def add_done(picked, score=5):
    plus._exec("INSERT INTO px_mock(user_id, picked, answers, started, deadline, state, "
               "score, total) VALUES(?,?,?,?,?,?,?,?)",
               (A, json.dumps(picked), "{}", "2026-12-26T10:00:00",
                "2026-12-26T10:10:00", "done", score, len(picked)))


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "هالة٢٥", "تالتة ثانوي", "معهد", "01000000021")
    db.touch_student(A, "هالة٢٥", "هالة٢٥")
    db.register_user(B, "نور٢٦", "أولى ثانوي", "معهد", "01000000022")
    db.touch_student(B, "نور٢٦", "نور٢٦")

    # ---------- إعادة المحاكاة
    text, kb = plus.mock_again(A)
    check("مفيش محاكاة", "لسه ما خلصتش" in text, text[:120])

    add_done([[1, 0], [1, 1], [2, 3]])
    before = plus._scalar("SELECT COUNT(*) FROM px_mock WHERE user_id=?", (A,))
    text, kb = plus.mock_again(A)
    after = plus._scalar("SELECT COUNT(*) FROM px_mock WHERE user_id=?", (A,))
    check("اتعملت محاكاة", int(after) == int(before) + 1, (before, after))
    check("نفس الأسئلة", "[[1, 0], [1, 1], [2, 3]]" in
          str(plus._one("SELECT picked FROM px_mock WHERE user_id=? AND state='live'",
                        (A,))["picked"]), "")
    check("النص فيه السؤال", "س" in text or "م" in text, text[:150])

    live = plus.mock_live(A)
    check("الجديدة شغالة", live is not None, live)
    text, kb = plus.mock_again(A)
    check("مش هيعيد وهو شغال", "محاكاة شغالة" in text, text[:120])

    # خلّصها واعمل إعادة تانية
    plus.mock_finish(A, live)
    text, kb = plus.mock_again(A)
    check("إعادة بعد الخلاص", "[[1, 0], [1, 1], [2, 3]]" in
          str(plus._one("SELECT picked FROM px_mock WHERE user_id=? AND state='live'",
                        (A,))["picked"]), text[:100])

    # محاكاة قديمة من غير أسئلة
    plus._exec("DELETE FROM px_mock WHERE user_id=?", (A,))
    add_done([])
    text, kb = plus.mock_again(A)
    check("مفيش أسئلة", "مفيهاش أسئلة" in text, text[:150])

    # ---------- فحص الشهادة
    check("كود فاضي", "اكتب رمز الشهادة" in plus.cert_check_text(""), "")
    check("كود مش موجود", "مفيش شهادة بالرمز" in plus.cert_check_text("QR-9-ZZZZZ"),
          plus.cert_check_text("QR-9-ZZZZZ")[:150])

    plus._exec("INSERT INTO px_certs(user_id, kind, ref, code) VALUES(?,?,?,?)",
               (A, "level", "3", "QR-3-ABCDE"))
    txt = plus.cert_check_text("QR-3-ABCDE")
    check("لقاها", "شهادة سليمة" in txt, txt[:200])
    check("فيه الاسم", "هالة٢٥" in txt, txt[:250])
    check("فيه النوع", "مستوى" in txt and "3" in txt, txt[:250])

    txt2 = plus.cert_check_text("  qr-3-abcde ")
    check("مش حساس للحالة", "شهادة سليمة" in txt2, txt2[:150])

    plus._exec("INSERT INTO px_certs(user_id, kind, ref, code) VALUES(?,?,?,?)",
               (B, "all", "0", "QR-ALL-QQQQQ"))
    txt3 = plus.cert_check_text("QR-ALL-QQQQQ")
    check("شهادة كورس", "نور٢٦" in txt3 and "كورس" in txt3, txt3[:250])

    # ---------- الدليل
    h = plus.help_lines()
    check("الدليل فيه mockagain", "/mockagain" in h, "")
    check("الدليل فيه certcheck", "/certcheck" in h, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات إعادة المحاكاة وفحص الشهادة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
