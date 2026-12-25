#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: مين قريب من شهادة /certqueue + كل أهدافك /goals (كوريو).

    python tests/certqueue_goals_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-cq-")
os.environ["DB_PATH"] = str(Path(TMP) / "cq.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 211001
B = 211002


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "إيمان"), (B, "شادي")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "0100000000%d" % (uid % 10))
        db.touch_student(uid, name, name)
    td = plus.today()

    # ---------- مين قريب من شهادة
    rows = plus.cert_queue()
    check("في البداية الكل بعيد", isinstance(rows, list), rows)
    check("مفيش حد فاضله ٢ درس", all(r["left"] <= 2 for r in rows), rows[:3])

    lv1 = plus.C.level(1)
    n_lessons = len(lv1["lessons"])
    for i in range(1, n_lessons + 1):
        plus._exec("INSERT INTO lesson_progress(user_id,level,lesson,seen_at) VALUES(?,?,?,?)",
                   (A, 1, i, td.isoformat() + " 12:00:00"))

    rows = plus.cert_queue()
    mine = [r for r in rows if r["uid"] == A and r["level"] == 1]
    check("إيمان ظهرت في القائمة", len(mine) == 1, rows[:4])
    check("فاضل ٠ درس", mine and mine[0]["left"] == 0, mine)
    check("الدقة محسوبة", mine and mine[0]["need"] >= 0, mine)
    check("الجاهزية حسب الدقة",
          mine and mine[0]["ready"] == (mine[0]["left"] == 0 and mine[0]["ok"] >= mine[0]["need"]),
          mine)

    txt = plus.cert_queue_text()
    check("النص فيه الاسم", "إيمان" in txt, txt[:400])
    check("النص فيه فاضلهم شوية", "فاضلهم شوية" in txt or "جاهزين" in txt, txt[:400])

    # ---------- كل أهدافك
    txt = plus.goals_text(A)
    check("الرسالة بتطلع", "أهدافك" in txt, txt[:200])

    plus.set_week_goal(A, 5)
    plus.set_daily_goal(A, 40)
    plus.set_focus_goal(A, 50)
    plus.set_fix_goal(A, 4)
    plus.set_streak_goal(A, 7)
    plus._exec("UPDATE students SET streak=7 WHERE user_id=?", (A,))

    rows = plus.all_goals(A)
    check("٥ أهداف", len(rows) == 5, [r["k"] for r in rows])
    kinds = {r["k"] for r in rows}
    check("كل الأنواع موجودة", kinds == {"week", "daily", "focus", "fix", "streak"}, kinds)
    streak = [r for r in rows if r["k"] == "streak"][0]
    check("السلسلة وصلت", streak["done"] == 7 and streak["hit"] is True, streak)
    fix = [r for r in rows if r["k"] == "fix"][0]
    check("هدف الأخطاء صفر", fix["done"] == 0 and fix["pct"] == 0, fix)

    txt = plus.goals_text(A)
    check("النص فيه وصلت", "وصلت" in txt, txt[:300])
    check("النص فيه السلسلة", "السلسلة" in txt, txt[:500])
    check("النص فيه أضعف هدف", "أضعف هدف" in txt, txt[:700])

    plus.set_fix_goal(A, 0)
    rows = plus.all_goals(A)
    check("إلغاء هدف الأخطاء", len(rows) == 4, [r["k"] for r in rows])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الشهادات والأهداف ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
