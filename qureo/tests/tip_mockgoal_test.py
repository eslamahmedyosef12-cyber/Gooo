#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: خطوتك الجاية /tip + هدف المحاكاة /mockgoal (كوريو).

    python tests/tip_mockgoal_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-tp-")
os.environ["DB_PATH"] = str(Path(TMP) / "tp.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 211901
B = 211902


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def mock_row(uid, started, state="done"):
    plus._exec("INSERT INTO px_mock(user_id,picked,answers,started,deadline,state,score,total) "
               "VALUES(?,?,?,?,?,?,?,?)",
               (uid, "[]", "{}", started, started, state, 5, 10))


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "ريم٢"), (B, "جاد")):
        db.register_user(uid, name, "تالتة ثانوي", "معهد", "0100000000%d" % (uid % 10))
        db.touch_student(uid, name, name)
    td = plus.today()

    # ---------- خطوتك الجاية
    t = plus.next_tip(B)
    check("طالب جديد: يبدأ", t["k"] in ("start", "cards", "mistakes"), t)
    txt = plus.tip_text(B)
    check("النص فيه خطوتك", "خطوتك الجاية" in txt, txt[:200])

    # سلسلة في الخطر
    plus._exec("UPDATE students SET streak=4, last_active=? WHERE user_id=?",
               ((td - dt.timedelta(days=1)).isoformat(), A))
    t = plus.next_tip(A)
    check("السلسلة أهم حاجة", t["k"] == "streak", t)

    # امتحان قريب أعلى من البطاقات (والسلسلة آمنة النهارده)
    plus.set_exam_date(A, (td + dt.timedelta(days=3)).isoformat())
    plus._exec("UPDATE students SET last_active=? WHERE user_id=?", (td.isoformat(), A))
    plus._exec("INSERT INTO px_srs(user_id,level,qidx,due,reps,interval_days) "
               "VALUES(?,?,?,?,?,?)", (A, 1, 1, td.isoformat(), 2, 5))
    t = plus.next_tip(A)
    check("الامتحان القريب أول", t["k"] == "exam", t)

    # مفيش امتحان قريب: البطاقات
    plus.set_exam_date(A, (td + dt.timedelta(days=40)).isoformat())
    plus._exec("UPDATE students SET last_active=? WHERE user_id=?", (td.isoformat(), A))
    t = plus.next_tip(A)
    check("البطاقات بعد كده", t["k"] == "cards", t)

    # ---------- هدف المحاكاة
    check("من غير هدف", "مفيش هدف متظبط" in plus.mock_goal_text(A),
          plus.mock_goal_text(A)[:200])

    ok, msg = plus.set_mock_goal(A, "abc")
    check("نص مرفوض", ok is False, msg)
    ok, msg = plus.set_mock_goal(A, "40")
    check("٤٠ مرفوض", ok is False, msg)
    ok, msg = plus.set_mock_goal(A, "3")
    check("هدف ٣ اتظبط", ok is True and plus.mock_goal(A) == 3, msg)

    mock_row(A, td.isoformat() + " 12:00:00")
    mock_row(A, td.isoformat() + " 12:30:00")
    mock_row(A, td.isoformat() + " 13:00:00", state="live")

    d = plus.mock_goal_state(A)
    check("٢ محاكاة مكتملة", d["done"] == 2, d["done"])
    check("٦٧٪", d["pct"] == 67, d["pct"])
    check("فاضل ١", d["left"] == 1, d["left"])

    txt = plus.mock_goal_text(A)
    check("النص فيه العدد", "2" in txt and "3" in txt, txt[:300])
    check("النص فيه فاضل", "فاضل" in txt, txt[:400])

    mock_row(A, td.isoformat() + " 14:00:00")
    txt = plus.mock_goal_text(A)
    check("النص فيه خلّصت", "خلّصت هدفك" in txt, txt[:400])

    ok, msg = plus.set_mock_goal(A, "0")
    check("إلغاء الهدف", ok is True and plus.mock_goal(A) == 0, msg)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الخطوة الجاية وهدف المحاكاة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
