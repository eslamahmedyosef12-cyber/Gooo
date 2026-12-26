#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: شركاء المراجعة /classpairs + مقارنة الأسبوع /pairweek (كوريو).

    python tests/classpairs_pairweek_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-pair-")
os.environ["DB_PATH"] = str(Path(TMP) / "pair.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B, C, D, NEW = 213001, 213002, 213003, 213004, 213005
OWNER = 777


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def add_quiz(uid, level, correct):
    for i in range(len(correct)):
        plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct,answered_at) "
                   "VALUES(?,?,?,?,?)",
                   (uid, level, i + 1, int(correct[i]),
                    plus.now().strftime("%Y-%m-%d %H:%M:%S")))


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "ياسمين٣"), (B, "عمر٣"), (C, "سلمى٣"), (D, "خالد٣")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "0100000000%d" % (uid % 10))
        db.touch_student(uid, name, name)
        plus._exec("UPDATE students SET last_active=? WHERE user_id=?",
                   (plus.now().strftime("%Y-%m-%d %H:%M:%S"), uid))

    # ---------- مفيش بيانات
    d = plus.class_pairs()
    check("مفيش أزواج لسه", d["pairs"] == [] and d["students"] == 0, d)
    check("نص فاضي", "مفيش طلاب" in plus.class_pairs_text(OWNER), plus.class_pairs_text(OWNER)[:200])
    check("طالب من غير شريك", "مفيش شريك" in plus.class_pairs_text(NEW),
          plus.class_pairs_text(NEW)[:200])
    check("مقارنة من غير شريك", "مفيش شريك" in plus.pair_week_text(NEW),
          plus.pair_week_text(NEW)[:200])

    # ---------- بيانات حقيقية: A و B أضعفهم م٢، C و D أضعفهم م٥
    add_quiz(A, 2, [1, 0, 0])
    add_quiz(B, 2, [1, 1, 0])
    add_quiz(C, 5, [0, 0, 1])
    add_quiz(D, 5, [1, 0, 0, 0])
    plus._exec("UPDATE students SET last_active=? WHERE user_id IN (?,?,?)",
               (plus.now().strftime("%Y-%m-%d %H:%M:%S"), A, C, D))

    check("أضعف مستوى A", plus.pair_weak_level(A) == 2, plus.pair_weak_level(A))
    d = plus.class_pairs()
    check("٤ طلاب", d["students"] == 4, d["students"])
    check("زوجين", len(d["pairs"]) == 2, d["pairs"])
    lvs = sorted(p["lv"] for p in d["pairs"])
    check("المستويات ٢ و٥", lvs == [2, 5], lvs)
    p2 = [p for p in d["pairs"] if p["lv"] == 2][0]
    check("الأعلى دقة أول", p2["a"]["uid"] == B and p2["b"]["uid"] == A, p2)

    mine = plus.pair_partner(A)
    check("شريك A هو B", mine and mine["partner"]["uid"] == B, mine)
    check("المستوى المشترك ٢", mine and mine["lv"] == 2, mine)
    txt = plus.class_pairs_text(A)
    check("نص الطالب فيه الشريك", "عمر٣" in txt, txt[:300])
    check("نص الطالب فيه drill", "/drill 2" in txt, txt[:400])
    txt = plus.class_pairs_text(OWNER)
    check("نص المشرف فيه الزوجين", "×" in txt, txt[:400])
    check("نص المشرف فيه العدد", "4" in txt, txt[:300])

    # ---------- مقارنة الأسبوع
    ts = plus.now().strftime("%Y-%m-%d %H:%M:%S")
    for i in range(4):
        plus._exec("INSERT INTO attempts(user_id,level,question,correct,created) VALUES(?,?,?,?,?)",
                   (A, 2, "q%d" % i, 1 if i < 3 else 0, ts))
    for i in range(2):
        plus._exec("INSERT INTO attempts(user_id,level,question,correct,created) VALUES(?,?,?,?,?)",
                   (B, 2, "q%d" % i, 0, ts))
    txt = plus.pair_week_text(A)
    check("فيه اسم الشريك", "عمر٣" in txt, txt[:400])
    check("متقدم عليه", "متقدم عليه" in txt, txt[:600])
    check("فيه الدقة", "دقة" in txt, txt[:600])
    txt = plus.pair_week_text(B)
    check("B شايف إنه متأخر", "متقدم عليك" in txt, txt[:600])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات شركاء المراجعة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
