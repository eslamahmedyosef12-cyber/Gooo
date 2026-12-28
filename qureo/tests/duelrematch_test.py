#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: إعادة التحدي /duelrematch + أهداف النوم/البرّه في /goals (كوريو).

    python tests/duelrematch_test.py
"""
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-dr-")
os.environ["DB_PATH"] = str(Path(TMP) / "dr.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 401301
B = 401302
C = 401303


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def make_duel(code, host, guest=None, state="done", picked=None):
    plus._exec("INSERT OR REPLACE INTO px_duel(code,host,guest,picked,state) "
               "VALUES(?,?,?,?,?)",
               (code, int(host), int(guest or 0),
                json.dumps(picked or [[1, 0], [1, 1]]), state))


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "شريف٦١", "أولى ثانوي", "معهد", "01000000171")
    db.touch_student(A, "شريف٦١", "شريف٦١")
    db.register_user(B, "عصام٦١", "أولى ثانوي", "معهد", "01000000172")
    db.touch_student(B, "عصام٦١", "عصام٦١")
    db.register_user(C, "خالد٦١", "أولى ثانوي", "معهد", "01000000173")

    # كود غلط
    ok, msg = plus.duel_rematch(A, "ZZZZZ")
    check("مفيش تحدي", ok is False and "مفيش تحدي" in msg, msg)

    make_duel("AAAAA", A, B, "done")
    ok, msg = plus.duel_rematch(C, "AAAAA")
    check("مش بتاعه", ok is False and "مش بتاعك" in msg, msg)

    make_duel("BBBBB", B, C, "live")
    ok, msg = plus.duel_rematch(B, "BBBBB")
    check("لسه شغال", ok is False and "ما خلصش" in msg, msg)

    # إعادة ناجحة
    ok, msg = plus.duel_rematch(A, "AAAAA")
    check("اتعمل", ok, msg)
    check("فيه كود جديد", "الكود الجديد" in msg, msg)

    live = plus.duel_active(A)
    check("تحدي شغال", live is not None, live)
    check("نفس الأسئلة", json.loads(live["picked"]) == [[1, 0], [1, 1]], live["picked"])
    check("هو الهوست", int(live["host"]) == A, live["host"])

    ok, msg = plus.duel_rematch(A, "AAAAA")
    check("عنده تحدي شغال", ok is False and "شغال" in msg, msg)

    # أهداف النوم والبرّه في /goals
    plus.set_offline_goal(A, 300)
    plus.offline_add(A, 3, 60)
    plus.sleep_add(A, 7)
    plus.set_sleep_goal(A, 8)

    txt = plus.goals_text(A)
    check("فيه هدف البرّه", "برّه البوت" in txt, txt[:600])
    check("فيه هدف النوم", "نومك" in txt, txt[:700])

    # من غير أهداف: مفيش سطور
    txt_b = plus.goals_text(B)
    check("حد تاني مفيش برّه", "برّه البوت" not in txt_b, txt_b[:400])
    check("حد تاني مفيش نوم", "نومك" not in txt_b, txt_b[:400])

    h = plus.help_lines()
    check("الدليل فيه duelrematch", "/duelrematch" in h)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات إعادة-التحدي ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
