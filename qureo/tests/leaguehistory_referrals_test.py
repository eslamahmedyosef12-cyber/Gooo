#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: نقاطك أسبوع بأسبوع /leaguehistory + الدعوات /referrals (كوريو).

    python tests/leaguehistory_referrals_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-lh-")
os.environ["DB_PATH"] = str(Path(TMP) / "lh.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 210801
B = 210802
C = 210803


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "سلمى"), (B, "خالد"), (C, "ندى")):
        db.register_user(uid, name, "ثانية ثانوي", "معهد", "0100000000%d" % (uid % 10))
        db.touch_student(uid, name, name)

    # ---------- نقاطك أسبوع بأسبوع
    check("من غير نقاط", "مفيش نقاط مسجلة" in plus.league_history_text(A),
          plus.league_history_text(A)[:200])

    weeks = ["2026-W40", "2026-W41", "2026-W42", "2026-W43"]
    for w, p in zip(weeks, (10, 40, 5, 25)):
        plus._exec("INSERT INTO px_league(user_id,week,points) VALUES(?,?,?)", (A, w, p))
    plus._exec("INSERT INTO px_league(user_id,week,points) VALUES(?,?,?)",
               (B, "2026-W43", 7))

    rows = plus.league_history(A, 8)
    check("٤ أسابيع", len(rows) == 4, len(rows))
    check("الأحدث الأول", rows[0]["week"] == "2026-W43" and rows[0]["points"] == 25, rows[0])
    check("أقدم أسبوع ١٠", rows[-1]["points"] == 10, rows[-1])
    check("أسبوع تاني مش بتاعه", len(plus.league_history(B, 8)) == 1,
          plus.league_history(B, 8))

    txt = plus.league_history_text(A)
    check("النص فيه أحسن أسبوع", "أحسن أسبوع" in txt, txt[:400])
    check("النص فيه ٤٠", "40" in txt, txt[:400])
    check("النص فيه المتوسط", "متوسطك" in txt, txt[:500])

    # ---------- الدعوات
    check("من غير دعوات", "مفيش دعوات" in plus.referrals_text(), plus.referrals_text()[:200])

    plus._exec("INSERT INTO px_ref(inviter,invited) VALUES(?,?)", (A, B))
    plus._exec("INSERT INTO px_ref(inviter,invited) VALUES(?,?)", (A, C))
    plus._exec("INSERT INTO px_ref(inviter,invited) VALUES(?,?)", (B, C + 1))

    rows = plus.referral_board()
    check("مُحيلين اتنين", len(rows) == 2, rows)
    check("سلمى الأول بـ٢", rows[0]["uid"] == A and rows[0]["n"] == 2, rows[0])
    check("خالد واحد", rows[1]["n"] == 1, rows[1])
    check("الاسم ظاهر", rows[0]["name"] == "سلمى", rows[0])

    txt = plus.referrals_text()
    check("النص فيه الإجمالي", "3" in txt, txt[:300])
    check("النص فيه سلمى", "سلمى" in txt, txt[:500])
    check("النص فيه التكريم", "كرّم" in txt, txt[:600])
    check("دعوات آخر ٧ أيام رقم", isinstance(plus.referrals_week(7), int),
          plus.referrals_week(7))

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات نقاط الأسابيع والدعوات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
