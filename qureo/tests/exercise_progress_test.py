#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: تقدّم تمارين المستوى /exprogress + طابور التمارين /exqueue (كوريو).

    python tests/exercise_progress_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-exp-")
os.environ["DB_PATH"] = str(Path(TMP) / "exp.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402
from content import level as clevel  # noqa: E402

FAILS = []
A = 244001


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def ex_idx(lv, ls):
    blocks = clevel(lv)["lessons"][ls - 1]["blocks"]
    return [j for j, b in enumerate(blocks) if b.get("t") == "ex"]


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "سلمى٢٢", "ثانية ثانوي", "معهد", "01000000002")
    db.touch_student(A, "سلمى٢٢", "سلمى٢٢")

    rows = plus.level_ex_rows(A, 1)
    check("صفوف المستوى متجيبة", bool(rows) and "total" in rows[0], rows[:1])
    with_ex = [r for r in rows if r["total"] >= 2]
    check("فيه دروس فيها تمارين", bool(with_ex), [(r["n"], r["total"]) for r in rows][:5])
    if not with_ex:
        print("FAIL: مفيش دروس بتمارين في المستوى 1")
        return 1
    t = with_ex[0]
    ls, idx = t["n"], ex_idx(1, t["n"])
    check("عدد التمارين مطابق للمحتوى", t["total"] == len(idx), (t["total"], len(idx)))

    # ---------- قبل أي تمرين
    txt, kb = plus.ex_progress_text(A, 1)
    check("فيه العنوان", "تمارين م1" in txt, txt[:200])
    check("بيقول صفر", "حليت <b>0</b>" in txt, txt[:300])
    check("الجاي موجود", "الجاي" in txt, txt[:600])
    check("زر التمرين شغال", bool(kb) and any(
        b.callback_data.startswith("lx:1:") for row in kb.inline_keyboard for b in row), kb)

    # ---------- نحل شوية
    for j in idx[:-1]:
        db.mark_exercise(A, 1, ls, j, "done")
    db.mark_exercise(A, 1, ls, idx[-1], "review")
    rows = plus.level_ex_rows(A, 1)
    row = [r for r in rows if r["n"] == ls][0]
    check("اتحسبوا متعلّمين", row["done"] == len(idx) - 1, row)
    check("اتحسبت المراجعة", row["review"] == 1, row)
    txt, _kb = plus.ex_progress_text(A, 1)
    check("فيه المراجعة", "محتاج مراجعة" in txt, txt[:400])
    check("فيه الدرس", ("%d/%d" % (len(idx) - 1, len(idx))) in txt, txt[:600])

    # ---------- الطابور: الدرس مفتوح ولسه فيه تمرين
    plus._exec("INSERT OR REPLACE INTO lesson_progress(user_id,level,lesson,seen_at) "
               "VALUES(?,?,?,?)", (A, 1, ls, "2026-01-02 10:00:00"))
    q = plus.ex_queue_rows(A, 8)
    check("الطابور فيه الدرس", any(r["lv"] == 1 and r["ls"] == ls for r in q), q)
    qtxt, qkb = plus.ex_queue_text(A)
    check("نص الطابور", "طابور التمارين" in qtxt, qtxt[:200])
    check("الطابور فيه زر", bool(qkb) and any(
        b.callback_data.startswith("lx:") for row in qkb.inline_keyboard for b in row), qkb)

    # ---------- نكمل التمرين الباقي → يخرج من الطابور
    db.mark_exercise(A, 1, ls, idx[-1], "done")
    q = plus.ex_queue_rows(A, 8)
    check("خرج من الطابور", not any(r["lv"] == 1 and r["ls"] == ls for r in q), q)
    qtxt, qkb = plus.ex_queue_text(A)
    check("طابور فاضي بيقول كده", ("مفيش دروس" in qtxt) or ("/resume" in qtxt), qtxt[:200])

    # ---------- مدخلات غلط
    bad, kb2 = plus.ex_progress_text(A, "x")
    check("مستوى غلط", "مش موجود" in bad, bad[:150])
    bad2, _ = plus.ex_progress_text(A, "999")
    check("مستوى مش موجود", "مش موجود" in bad2, bad2[:150])

    # ---------- جاهزية المستوى بقت بتعرض التمارين
    ready = plus.level_ready_text(A, 1)
    check("جاهزية فيها سطر التمارين", "تمارين:" in ready, ready[:500])

    print()
    if FAILS:
        print("FAILS: %s" % ", ".join(FAILS))
        return 1
    print("كل اختبارات تمارين المستوى ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
