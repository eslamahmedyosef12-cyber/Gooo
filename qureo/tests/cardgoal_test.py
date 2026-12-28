#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: هدف البطاقات /cardgoal + بطاقات الفصل /classcards (كوريو).

    python tests/cardgoal_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-cg-")
os.environ["DB_PATH"] = str(Path(TMP) / "cg.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 401401
B = 401402


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def add_card(uid, lv, qidx, last=None):
    plus._exec("INSERT OR REPLACE INTO px_srs(user_id,level,qidx,ease,interval_days,"
               "reps,lapses,due,last) VALUES(?,?,?,2.5,1,1,0,?,?)",
               (int(uid), int(lv), int(qidx), plus.today().isoformat(), last))


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "بشير٦٢", "أولى ثانوي", "معهد", "01000000181")
    db.touch_student(A, "بشير٦٢", "بشير٦٢")
    db.register_user(B, "فادي٦٢", "أولى ثانوي", "معهد", "01000000182")
    db.touch_student(B, "فادي٦٢", "فادي٦٢")

    # هدف البطاقات
    check("مفيش هدف", plus.card_goal(A) == 0, plus.card_goal(A))
    check("مفيش سطر", plus.card_goal_line(A) == "", plus.card_goal_line(A))
    ok, msg = plus.set_card_goal(A, 10)
    check("اتحدد", ok and plus.card_goal(A) == 10, msg)
    check("حروف مرفوضة", plus.set_card_goal(A, "س")[0] is False)
    check("سالب مرفوض", plus.set_card_goal(A, -1)[0] is False)
    check("كبير مرفوض", plus.set_card_goal(A, 500)[0] is False)

    check("صفر مراجعة", plus.cards_done_today(A) == 0, plus.cards_done_today(A))
    add_card(A, 1, 0, last=plus.today().isoformat())
    add_card(A, 1, 1, last=plus.today().isoformat())
    add_card(A, 1, 2)
    check("٢ النهارده", plus.cards_done_today(A) == 2, plus.cards_done_today(A))

    line = plus.card_goal_line(A)
    check("فيه النسبة", "20%" in line, line)
    t = plus.card_goal_text(A)
    check("فيه الهدف", "10" in t, t[:400])
    check("فيه الفاضل", "8" in t, t[:500])
    check("فيه المستحق", "3" in t, t[:500])

    # في /goals
    goals = plus.goals_text(A)
    check("في /goals", "بطاقات النهارده" in goals, goals[:700])

    # بطاقات الفصل
    plus._exec("INSERT OR REPLACE INTO px_srs(user_id,level,qidx,ease,interval_days,"
               "reps,lapses,due,last) VALUES(?,?,?,2.5,1,1,0,?,NULL)",
               (B, 2, 0, plus.today().isoformat()))
    rows = plus.class_cards_rows()
    check("طلابين", len(rows) == 2, rows)
    check("الترتيب", rows[0]["due"] >= rows[1]["due"], rows)

    s = plus.class_cards_stats()
    check("إجمالي ٤", s["total_due"] == 4, s)
    check("مفيش متأخر", s["behind"] == 0, s)

    for i in range(12):
        add_card(B, 3, i, last=None)
    s = plus.class_cards_stats()
    check("متأخر واحد", s["behind"] == 1, s)

    t = plus.class_cards_text()
    check("فيه العنوان", "بطاقات الفصل" in t, t[:200])
    check("فيه الإجمالي", "إجمالي المستحق" in t, t[:400])
    check("فيه التحذير", "١٠ بطاقات أو أكتر" in t, t[:600])

    # صفر يلغي
    ok, msg = plus.set_card_goal(A, 0)
    check("اتلغى", ok and plus.card_goal(A) == 0, msg)

    h = plus.help_lines()
    check("الدليل فيه cardgoal", "/cardgoal" in h)
    check("الدليل فيه classcards", "/classcards" in h)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات هدف-البطاقات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
