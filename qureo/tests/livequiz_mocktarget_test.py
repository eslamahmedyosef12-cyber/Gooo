#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: مسابقة الفصل الحيّة /livequiz + /answer، وهدف المحاكاة /mocktarget (كوريو).

    python tests/livequiz_mocktarget_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-live-")
os.environ["DB_PATH"] = str(Path(TMP) / "live.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B = 214001, 214002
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
    for uid, name in ((A, "ياسمين٤"), (B, "عمر٤")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "0100000000%d" % (uid % 10))
        db.touch_student(uid, name, name)

    # ---------- هدف المحاكاة
    check("من غير هدف", plus.mock_target(A) == 0, plus.mock_target(A))
    txt = plus.mock_target_text(A)
    check("نص من غير هدف", "مفيش هدف" in txt, txt[:200])
    ok, msg = plus.set_mock_target(A, "abc")
    check("نص مرفوض", ok is False, msg)
    ok, msg = plus.set_mock_target(A, "140")
    check("فوق ١٠٠ مرفوض", ok is False, msg)
    ok, msg = plus.set_mock_target(A, "80")
    check("٨٠ اتظبط", ok is True and plus.mock_target(A) == 80, msg)

    db.save_exam(A, "mock", 6, 10)
    txt = plus.mock_target_text(A)
    check("فيه آخر محاكاة", "60%" in txt, txt[:400])
    check("فيه فاضل", "فاضل" in txt and "20" in txt, txt[:400])
    db.save_exam(A, "mock", 9, 10)
    txt = plus.mock_target_text(A)
    check("عدّى الهدف", "عدّيت الهدف" in txt, txt[:400])
    ok, msg = plus.set_mock_target(A, "0")
    check("إلغاء الهدف", ok is True and plus.mock_target(A) == 0, msg)

    # ---------- المسابقة الحيّة
    check("مفيش مسابقة", plus.live_quiz_state() is None, plus.live_quiz_state())
    ok, msg = plus.live_quiz_answer(A, "1", "A")
    check("إجابة من غير مسابقة", ok is False and "مفيش مسابقة" in msg, msg)
    txt = plus.live_quiz_text(OWNER)
    check("نص من غير مسابقة", "مفيش مسابقة" in txt, txt[:200])

    ok, msg = plus.live_quiz_start("abc")
    check("مستوى مش رقم", ok is False, msg)
    ok, msg = plus.live_quiz_start("999")
    check("مستوى بره المدى", ok is False, msg)

    ok, msg = plus.live_quiz_start("1")
    check("المسابقة بدأت", ok is True, msg)
    d = plus.live_quiz_state()
    qs = (d or {}).get("qs") or []
    check("٥ أسئلة", len(qs) == 5, len(qs))
    check("كل سؤال له اختيارات", all(len(q.get("o") or []) >= 2 for q in qs), qs[:1])
    check("كل سؤال له إجابة", all(0 <= int(q.get("a") or 0) < len(q["o"]) for q in qs), qs[:1])

    q1 = qs[0]
    right = "ABCD"[int(q1["a"])]
    wrong = "ABCD"[0 if int(q1["a"]) != 0 else 1]
    before = db.xp_of(A)
    ok, msg = plus.live_quiz_answer(A, "1", wrong)
    check("إجابة غلط اتسجلت", ok is True and "غلط" in msg, msg)
    check("الغلط ماخدش XP", db.xp_of(A) == before, db.xp_of(A))
    ok, msg = plus.live_quiz_answer(A, "1", right)
    check("مش بيتجاوب مرتين", ok is False and "جاوبت" in msg, msg)
    ok, msg = plus.live_quiz_answer(B, "1", right)
    check("صح للطالب التاني", ok is True and "صح" in msg, msg)
    check("الصح خد XP", db.xp_of(B) > 0, db.xp_of(B))

    ok, msg = plus.live_quiz_answer(A, "9", "A")
    check("سؤال بره المدى", ok is False and "مفيش سؤال" in msg, msg)
    ok, msg = plus.live_quiz_answer(A, "2", "Z")
    check("حرف غلط", ok is False and "حرف" in msg, msg)

    board = plus.live_quiz_board()
    check("طالبين في الترتيب", len(board) == 2, board)
    check("اللي جاوب صح الأول", board[0]["uid"] == B, board)
    check("اسم الطالب ظاهر", board[0]["name"] == "عمر٤", board[0])

    txt = plus.live_quiz_text(OWNER)
    check("نص المشرف فيه الأسئلة", "✅" in txt, txt[:300])
    txt = plus.live_quiz_text(A)
    check("نص الطالب فيه جاوبت", "جاوبت" in txt, txt[:400])
    check("نص الطالب مافيهوش الإجابة الصح", "✅" not in txt, txt[:300])

    txt = plus.live_quiz_end()
    check("المسابقة اتقفلت", "خلصت المسابقة" in txt, txt[:200])
    check("الفايز في النتيجة", "عمر٤" in txt, txt[:400])
    check("الحالة بقت مقفولة", (plus.live_quiz_state() or {}).get("on") == 0,
          plus.live_quiz_state())
    ok, msg = plus.live_quiz_answer(A, "2", "A")
    check("مفيش إجابة بعد القفل", ok is False, msg)
    txt = plus.live_quiz_text(OWNER)
    check("آخر مسابقة ظاهرة", "آخر مسابقة" in txt, txt[:300])
    check("قفل مسابقة مقفولة", "مفيش مسابقة" in plus.live_quiz_end(),
          plus.live_quiz_end()[:120])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات المسابقة الحيّة وهدف المحاكاة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
