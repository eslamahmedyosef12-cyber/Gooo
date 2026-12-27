#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: فتح تمرين مباشرة /practice + دقتك أسبوع بأسبوع /acctrend (كوريو).

    python tests/practice_acctrend_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-pa-")
os.environ["DB_PATH"] = str(Path(TMP) / "pa.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402
from content import level as clevel  # noqa: E402

FAILS = []
A = 288001


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def has_ex(lv, ls):
    blocks = clevel(lv)["lessons"][ls - 1]["blocks"]
    return [j for j, b in enumerate(blocks) if b.get("t") == "ex"]


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "رنا٢٢", "أولى ثانوي", "معهد", "01000000007")
    db.touch_student(A, "رنا٢٢", "رنا٢٢")

    # ---------- درس فيه تمارين
    ls = None
    for i in range(1, len(clevel(1)["lessons"]) + 1):
        if len(has_ex(1, i)) >= 2:
            ls = i
            break
    check("فيه درس بتمارين", ls is not None, ls)
    idx = has_ex(1, ls)
    check("عدد التمارين", len(idx) >= 2, idx)

    txt, kb = plus.practice_entry(A, 1, ls)
    check("فيه العنوان", "تمرين" in txt and "م1" in txt, txt[:200])
    check("فيه زر", bool(kb) and any(b.callback_data.startswith("lx:1:%d:" % ls)
                                     for row in kb.inline_keyboard for b in row), kb)

    txt2, _kb = plus.practice_entry(A, 1, ls, 2)
    check("تمرين معيّن", "تمرين 2 من" in txt2, txt2[:200])

    txt3, _ = plus.practice_entry(A, "x", "y")
    check("مدخلات غلط", "practice" in txt3, txt3[:120])
    txt4, _ = plus.practice_entry(A, 1, 999)
    check("درس مش موجود", "مش موجود" in txt4, txt4[:120])

    # درس من غير تمارين
    bare = None
    for i in range(1, len(clevel(1)["lessons"]) + 1):
        if not has_ex(1, i):
            bare = i
            break
    if bare:
        txt5, _ = plus.practice_entry(A, 1, bare)
        check("درس من غير تمارين", "مفيهوش تمارين" in txt5, txt5[:120])

    # بعد ما يعلّم الكل، يفتح الأول
    for j in idx:
        db.mark_exercise(A, 1, ls, j, "done")
    txt6, _ = plus.practice_entry(A, 1, ls)
    check("بعد ما خلص الكل يفتح الأول", "تمرين 1 من" in txt6, txt6[:200])
    check("بيقول إنه متعلّم", "حليته" in txt6, txt6[:400])

    # ---------- دقة أسبوع بأسبوع
    today = dt.date.fromisoformat(plus.today().isoformat())
    def ins(days_ago, correct):
        d = (today - dt.timedelta(days=days_ago)).isoformat() + " 10:00:00"
        plus._exec("INSERT INTO attempts(user_id,level,question,correct,created) VALUES(?,?,?,?,?)",
                   (A, 1, "س", correct, d))
    for c in (1, 1, 1, 0):      # الأسبوع الحالي: 3 من 4
        ins(1, c)
    for c in (1, 0, 0, 0, 0):   # الأسبوع اللي فات: 1 من 5
        ins(8, c)

    rows = plus.accuracy_weeks(A, 3)
    check("٣ أسابيع", len(rows) == 3, len(rows))
    check("الأسبوع الحالي", rows[0]["n"] == 4 and rows[0]["ok"] == 3 and rows[0]["acc"] == 75, rows[0])
    check("الأسبوع اللي فات", rows[1]["n"] == 5 and rows[1]["acc"] == 20, rows[1])
    check("أسبوع فاضي", rows[2]["n"] == 0 and rows[2]["acc"] is None, rows[2])

    txt = plus.accuracy_weeks_text(A, 3)
    check("عنوان الدقة", "دقتك أسبوع بأسبوع" in txt, txt[:200])
    check("فيه 75", "75%" in txt, txt[:400])
    check("فيه الزيادة", "زادت" in txt, txt[:600])
    check("فيه أضعف أسبوع", "أضعف أسبوع" in txt, txt[:700])

    empty = plus.accuracy_weeks_text(288999, 3)
    check("طالب من غير إجابات", "مفيش إجابات" in empty, empty[:150])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات فتح التمرين ودقة الأسابيع ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
