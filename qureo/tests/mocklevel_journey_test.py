#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: دقة المحاكاة لكل مستوى /mocklevel + رحلتك /journey (كوريو).

    python tests/mocklevel_journey_test.py
"""
import datetime as dt
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-ml-")
os.environ["DB_PATH"] = str(Path(TMP) / "ml.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 211701
B = 211702


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "آية"), (B, "وليد")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "0100000000%d" % (uid % 10))
        db.touch_student(uid, name, name)
    td = plus.today()

    # ---------- دقة المحاكاة لكل مستوى
    check("من غير محاكاة", "مفيش محاكاة فيها إجابات" in plus.mock_level_text(A),
          plus.mock_level_text(A)[:200])

    # أسئلة موجودة فعلاً في المحتوى: ندوّر عليها بدل ما نفترض الأرقام
    l1 = [i for i in range(1, 12) if plus.q_of(1, i)]
    l2 = [i for i in range(1, 12) if plus.q_of(2, i)]
    check("فيه أسئلة في المحتوى", bool(l1) and bool(l2), (l1, l2))
    q1 = plus.q_of(1, l1[0]) or {}
    q2 = plus.q_of(1, l1[0]) or {}
    q3 = plus.q_of(2, l2[0]) or {}
    right1 = int(q1.get("answer", -1))
    wrong1 = (right1 + 1) % max(1, len(q1.get("options") or [1, 2]))
    right3 = int(q3.get("answer", -1))
    wrong3 = (right3 + 1) % max(1, len(q3.get("options") or [1, 2]))

    picked = [[1, l1[0]], [2, l2[0]]]
    answers = {"0": right1, "1": wrong3}
    plus._exec("INSERT INTO px_mock(user_id,picked,answers,started,deadline,state,score,total) "
               "VALUES(?,?,?,?,?,?,?,?)",
               (A, json.dumps(picked), json.dumps(answers),
                td.isoformat() + " 12:00:00", td.isoformat() + " 12:10:00", "done", 1, 2))

    rows = {r["level"]: r for r in plus.mock_level(A)}
    check("مستويين", len(rows) == 2, rows)
    check("مستوى ١: ١ من ١", rows[1]["n"] == 1 and rows[1]["ok"] == 1, rows[1])
    check("مستوى ١: ١٠٠٪", rows[1]["pct"] == 100, rows[1])
    check("مستوى ٢: ٠ من ١", rows[2]["n"] == 1 and rows[2]["ok"] == 0, rows[2])
    check("الأضعف الأول", plus.mock_level(A)[0]["level"] == 2, plus.mock_level(A)[0])

    txt = plus.mock_level_text(A)
    check("النص فيه الأسئلة", "أسئلة محلولة" in txt, txt[:300])
    check("النص فيه مستوى", "مستوى" in txt, txt[:400])
    check("النص فيه ضعف مستوى", "محتاج ٣ أسئلة" in txt or "أضعف مستوى" in txt, txt[:600])

    # ---------- رحلتك
    d = plus.journey(A)
    check("فيه تاريخ بداية", bool(d["first"]), d)
    check("أيام نشاط", d["active_days"] >= 1, d["active_days"])
    check("طول الرحلة", d["days"] is not None and d["days"] >= 1, d["days"])

    txt = plus.journey_text(A)
    check("النص فيه بدأت", "بدأت" in txt, txt[:300])
    check("النص فيه أيام نشاط", "أيام نشاط" in txt, txt[:400])
    check("النص فيه الانتظام", "نسبة الانتظام" in txt, txt[:500])

    plus._exec("INSERT INTO lesson_progress(user_id,level,lesson,seen_at) VALUES(?,?,?,?)",
               (A, 1, 1, td.isoformat() + " 12:00:00"))
    d = plus.journey(A)
    check("درس واحد", d["lessons"] == 1, d["lessons"])

    d2 = plus.journey(211799)
    check("طالب مش مسجل", d2["first"] == "" and d2["days"] is None, d2)
    txt2 = plus.journey_text(211799)
    check("النص بيطلب تسجيل", "مفيش تسجيل" in txt2, txt2[:200])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات دقة المحاكاة والرحلة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
