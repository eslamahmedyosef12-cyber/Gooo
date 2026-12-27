#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: بحث في الأخطاء /missfind + بحث في التمارين /exfind (كوريو).

    python tests/missfind_exfind_test.py
"""
import os
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-mf-")
os.environ["DB_PATH"] = str(Path(TMP) / "mf.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402
from content import level as clevel  # noqa: E402

FAILS = []
A = 376001


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "شيماء٢٢", "أولى ثانوي", "معهد", "01000000015")
    db.touch_student(A, "شيماء٢٢", "شيماء٢٢")

    # ---------- بحث في الأخطاء
    check("كلمة فاضية", "missfind" in plus.miss_find_text(A, ""), plus.miss_find_text(A, "")[:120])
    check("مفيش أخطاء", "مفيش أخطاء فيها" in plus.miss_find_text(A, "Hello"),
          plus.miss_find_text(A, "Hello")[:150])

    quiz = clevel(1)["quiz"]
    target_q = None
    for i, q in enumerate(quiz):
        if "Hello" in str(q.get("q") or ""):
            target_q = i
            break
    check("فيه سؤال فيه Hello", target_q is not None, target_q)

    plus._exec("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
               "VALUES(?,?,?,?,?,?)", (A, 1, target_q, 3, 0, "2026-12-20 10:00:00"))
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
               "VALUES(?,?,?,?,?,?)", (A, 1, 1, 1, 0, "2026-12-20 10:00:00"))
    plus.set_mistake_reason(A, 1, target_q, "نسيان")

    rows = plus.miss_find_rows(A, "Hello")
    check("لقى السؤال", len(rows) == 1 and rows[0]["qidx"] == target_q, rows)
    check("فيه عدد الغلطات", rows[0]["hits"] == 3, rows[0])
    check("فيه السبب", rows[0]["reason"] == "نسيان", rows[0])

    txt = plus.miss_find_text(A, "Hello")
    check("عنوان البحث", "بحث في أخطائك" in txt, txt[:200])
    check("فيه النتيجة", "م1" in txt and "Hello" in txt, txt[:400])
    check("فيه السبب في النص", "نسيان" in txt, txt[:500])

    check("مفيش نتيجة", "مفيش أخطاء فيها" in plus.miss_find_text(A, "zzzqqq"),
          plus.miss_find_text(A, "zzzqqq")[:150])

    # ---------- بحث في التمارين
    check("كلمة فاضية", "exfind" in plus.ex_find_text(A, ""), plus.ex_find_text(A, "")[:120])

    lv = ls = None
    word = None
    for lvn in (1, 2):
        for lsn, lesson in enumerate(clevel(lvn)["lessons"], 1):
            for b in lesson["blocks"]:
                if b.get("t") != "ex":
                    continue
                prompt = " ".join(str(x) for x in (b.get("prompt") or []))
                for tok in re.findall(r"[A-Za-z]{5,}", prompt):
                    word = tok
                    lv, ls = lvn, lsn
                    break
                if word:
                    break
            if word:
                break
        if word:
            break
    check("فيه كلمة في تمارين", word is not None, word)

    rows = plus.ex_find_rows(A, word)
    check("لقى تمارين", bool(rows), rows[:2])
    check("فيه المستوى والدرس", any(r["lv"] == lv and r["ls"] == ls for r in rows), rows[:2])

    txt = plus.ex_find_text(A, word)
    check("عنوان التمارين", "بحث في التمارين" in txt, txt[:200])
    check("فيه النتيجة", "نتيجة لـ" in txt, txt[:300])
    check("فيه فتح التمرين", "/practice" in txt, txt[:600])

    check("مفيش تمارين", "مفيش تمارين فيها" in plus.ex_find_text(A, "zzzqqq"),
          plus.ex_find_text(A, "zzzqqq")[:150])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات البحث في الأخطاء والتمارين ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
