#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: سلسلة الإجابات الصح /answerstreak + أسباب لكل مستوى /reasonlevel (كوريو).

    python tests/answer_streak_reasonlevel_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-as-")
os.environ["DB_PATH"] = str(Path(TMP) / "as.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 277001


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "مروة٢٢", "أولى ثانوي", "معهد", "01000000005")
    db.touch_student(A, "مروة٢٢", "مروة٢٢")

    # ---------- فاضي
    check("سلسلة فاضية", "لسه مفيش إجابات" in plus.answer_streak_text(A),
          plus.answer_streak_text(A)[:150])
    check("أسباب لكل مستوى فاضية", "مفيش أخطاء عليها سبب" in plus.reason_level_text(A),
          plus.reason_level_text(A)[:150])

    # ---------- نزرع إجابات: صح صح غلط صح صح صح غلط صح
    seq = [1, 1, 0, 1, 1, 1, 0, 1]
    for i, c in enumerate(seq):
        plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct,answered_at) "
                   "VALUES(?,?,?,?,?)", (A, 1, i, c, "2026-12-%02d 10:00:00" % (10 + i)))
    d = plus.answer_streak_stats(A)
    check("العدد", d["total"] == 8 and d["right"] == 6, d)
    check("أطول سلسلة", d["best"] == 3, d)
    check("الحالية", d["live"] == 1, d)
    check("متوسط الفاصل", d["avg_gap"] == 2, d)

    txt = plus.answer_streak_text(A)
    check("عنوان السلسلة", "سلسلة إجاباتك الصح" in txt, txt[:200])
    check("فيه أطول", "أطول سلسلة صح" in txt and "3" in txt, txt[:300])
    check("فيه الفاضل", "فاضل" in txt or "أحسن من أي وقت" in txt, txt[:400])

    # ---------- كله صح من الأول
    B = 277002
    db.register_user(B, "هدى٢٢", "أولى ثانوي", "معهد", "01000000006")
    for i in range(6):
        plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct,answered_at) "
                   "VALUES(?,?,?,?,?)", (B, 1, i, 1, "2026-12-%02d 10:00:00" % (10 + i)))
    d2 = plus.answer_streak_stats(B)
    check("كله صح", d2["live"] == 6 and d2["best"] == 6, d2)
    check("أحسن من أي وقت", "أحسن من أي وقت" in plus.answer_streak_text(B),
          plus.answer_streak_text(B)[:300])

    # ---------- أسباب لكل مستوى
    for qidx, reason in [(0, "نسيان"), (1, "نسيان"), (2, "فهم")]:
        plus._exec("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
                   "VALUES(?,?,?,?,?,?)", (A, 1, qidx, 1, 0, "2026-12-20 10:00:00"))
        plus.set_mistake_reason(A, 1, qidx, reason)
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
               "VALUES(?,?,?,?,?,?)", (A, 2, 0, 1, 0, "2026-12-20 10:00:00"))
    plus.set_mistake_reason(A, 2, 0, "قراءة")

    rows = plus.reason_level_rows(A)
    check("مستويين", [r["lv"] for r in rows] == [1, 2], rows)
    check("أكتر مستوى الأول", rows[0]["total"] == 3 and rows[0]["top"] == "نسيان", rows[0])
    check("المستوى التاني", rows[1]["top"] == "قراءة" and rows[1]["top_n"] == 1, rows[1])

    ltxt = plus.reason_level_text(A)
    check("عنوان المستويات", "أسباب أخطائك لكل مستوى" in ltxt, ltxt[:200])
    check("فيه م1", "م1" in ltxt and "نسيان" in ltxt, ltxt[:400])
    check("فيه م2", "م2" in ltxt, ltxt[:500])
    check("فيه البداية", "ابدأ بمستوى" in ltxt, ltxt[:700])
    check("فيه العلاج", "/cards" in ltxt, ltxt[:800])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات سلسلة الإجابات وأسباب المستويات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
