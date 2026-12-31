#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /attendgoal (هدف الحضور) + /challengeboard (ترتيب التحدي) — كوريو.

    python tests/attendgoal_challengeboard_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-agc-")
os.environ["DB_PATH"] = str(Path(TMP) / "agc.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 300501
B = 300502


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "يوسف"), (B, "مريم")):
        db.register_user(uid, name, "تالتة ثانوي", "معهد", "0100000000%d" % (uid % 10))
        db.touch_student(uid, name, name)

    # ---------- ١) مفيش حصص
    txt = plus.attend_goal_text(A)
    check("مفيش حصص", "مفيش حصص مسجلة" in txt, txt[:200])
    ok, msg = plus.attend_goal_set(A, "90")
    check("الهدف اتحدد من غير حصص", ok is True, msg)
    check("الهدف محفوظ", plus.attend_goal_get(A) == 90, plus.attend_goal_get(A))

    # ---------- ٢) هدف غلط
    ok, msg = plus.attend_goal_set(A, "20")
    check("أقل من ٥٠ مرفوض", ok is False, msg)
    ok, msg = plus.attend_goal_set(A, "200")
    check("أكتر من ١٠٠ مرفوض", ok is False, msg)
    ok, msg = plus.attend_goal_set(A, "abc")
    check("مش رقم مرفوض", ok is False, msg)
    check("الهدف ما اتغيرش", plus.attend_goal_get(A) == 90, plus.attend_goal_get(A))

    # ---------- ٣) ٤ حصص: حضر ٢
    plus._ensure_attend()
    for i in range(4):
        plus._exec("INSERT OR IGNORE INTO px_attend(session,user_id,at) VALUES(?,?,?)",
                   ("2026-12-2%d 10:00:00.000" % i, B, "2026-12-2%d 10:05:00" % i))
    for i in range(2):
        plus._exec("INSERT OR IGNORE INTO px_attend(session,user_id,at) VALUES(?,?,?)",
                   ("2026-12-2%d 10:00:00.000" % i, A, "2026-12-2%d 10:06:00" % i))
    rate = plus.attend_rate(A)
    check("نسبة الحضور ٥٠٪", rate["pct"] == 50 and rate["total"] == 4, rate)

    txt = plus.attend_goal_text(A)
    check("النص فيه النسبة", "50%" in txt, txt[:300])
    check("النص فيه الهدف", "90%" in txt, txt[:400])
    check("النص فيه ناقص", "ناقص" in txt, txt[:400])
    check("النص فيه كام حصة محتاجة", "محتاج تحضر" in txt, txt[:500])

    ok, msg = plus.attend_goal_set(A, "50")
    check("هدف ٥٠٪ وانت عليه", ok is True and "أصلًا" in msg, msg)

    # ---------- ٤) ترتيب التحدي
    txt = plus.challenge_board_text(A)
    check("مفيش مشاركات", "مفيش مشاركات" in txt, txt[:200])

    ts = plus.now().strftime("%Y-%m-%d %H:%M:%S")
    for uid, n in ((A, 3), (B, 5)):
        for _ in range(n):
            plus._exec("INSERT INTO px_events(user_id,kind,data,ts) VALUES(?,?,?,?)",
                       (uid, "qotd", "ok", ts))
    d = plus.challenge_board()
    check("إجمالي ٨ إجابات", d["total"] == 8, d["total"])
    check("مريم الأول", d["rows"][0]["uid"] == B and d["rows"][0]["n"] == 5, d["rows"][0])
    check("يوسف التاني", d["rows"][1]["uid"] == A and d["rows"][1]["n"] == 3, d["rows"][1])
    check("النسبة محسوبة", d["rows"][0]["pct"] in (62, 63), d["rows"][0])

    txt = plus.challenge_board_text(A)
    check("النص فيه الترتيب", "🥇" in txt and "مريم" in txt, txt[:400])
    check("النص فيه نصيبك", "انت رقم" in txt, txt[:500])
    check("النص فيه التقدم", "classquest" in txt, txt[-200:])

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
