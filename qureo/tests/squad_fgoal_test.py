#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار فريق الأسبوع /squad وهدف التركيز /fgoal (كوريو).

    python tests/squad_fgoal_test.py
"""
import asyncio
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-sq-")
os.environ["DB_PATH"] = str(Path(TMP) / "sq.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B, Cc, D = 10011, 10012, 10013, 10014


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def league(uid, points):
    with db.connection() as c:
        c.execute("INSERT OR REPLACE INTO px_league(user_id,week,points) VALUES(?,?,?)",
                  (uid, plus.week_key(), int(points)))


def focus(uid, minutes, day=None):
    day = day or plus.today().isoformat()
    with db.connection() as c:
        c.execute("INSERT INTO px_focus(user_id,minutes,started,ends,state) "
                  "VALUES(?,?,?,?, 'done')", (uid, int(minutes), day + "T10:00:00",
                                              day + "T10:30:00"))


async def run():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "أحمد"), (B, "منى"), (Cc, "سامي"), (D, "هدى")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "01000000000")
        db.touch_student(uid, name, name)

    # ---------- فريق: لسه مشتركش
    check("مش في فريق", plus.squad_of(A) is None, plus.squad_of(A))
    text = plus.squad_text(A)
    check("النص بيشرح", "لسه مش في فريق" in text, text[:150])
    kb = plus.squad_kb(A)
    labels = [b.text for row in kb.inline_keyboard for b in row]
    check("زرار الدخول", any("ادخل فريق" in x for x in labels), labels)

    # ---------- ٤ طلاب → فريقين (٣ + ١)
    team_a, new_a = plus.squad_join(A)
    team_b, new_b = plus.squad_join(B)
    team_c, new_c = plus.squad_join(Cc)
    team_d, new_d = plus.squad_join(D)
    check("أول واحد فريق ١", team_a == 1 and new_a, (team_a, new_a))
    check("التلاتة مع بعض", team_a == team_b == team_c == 1, (team_a, team_b, team_c))
    check("الرابع فريق ٢", team_d == 2, team_d)

    again, new_again = plus.squad_join(A)
    check("الدخول تاني مش بيعمل فريق جديد", again == 1 and new_again is False, (again, new_again))

    league(A, 40)
    league(B, 90)
    league(Cc, 10)
    rows = plus.squad_members(A)
    check("٣ في الفريق", len(rows) == 3, rows)
    check("منى الأولي بالنقاط", int(rows[0]["user_id"]) == B, rows[0])
    check("نقاط الأسبوع", plus.squad_week_points(B) == 90, plus.squad_week_points(B))

    text = plus.squad_text(A)
    check("النص فيه منى", "منى" in text, text[:300])
    check("النص فيه أنت", "أنت" in text, text)
    check("النص فيه ٩٠", "90" in text, text)
    check("النص بيحسب الفارق", "فاضل" in text and "50" in text, text)

    # ---------- هدى لوحدها
    text_d = plus.squad_text(D)
    check("هدى فاضل مكانين", "فاضل" in text_d and "2" in text_d, text_d)

    # ---------- خروج
    plus.squad_leave(Cc)
    check("سامي خرج", plus.squad_of(Cc) is None, plus.squad_of(Cc))
    check("الفريق بقى ٢", len(plus.squad_members(A)) == 2, plus.squad_members(A))

    # ---------- هدف التركيز
    check("مفيش هدف", plus.focus_goal(A) == 0, plus.focus_goal(A))
    text = plus.focus_goal_text(A)
    check("النص بيشرح التحديد", "/fgoal" in text, text[:150])

    ok, msg = plus.set_focus_goal(A, 25)
    check("الهدف اتحدد", ok and plus.focus_goal(A) == 25, msg)
    ok2, _m = plus.set_focus_goal(A, 1)
    check("هدف صغير مرفوض", not ok2, ok2)
    ok3, _m = plus.set_focus_goal(A, "abc")
    check("هدف مش رقم مرفوض", not ok3, ok3)

    text = plus.focus_goal_text(A)
    check("النص فيه ٢٥", "25" in text, text[:300])
    check("النص فيه فاضل", "فاضل" in text, text)

    focus(A, 15)
    check("النهارده ١٥", plus.focus_today(A) == 15, plus.focus_today(A))
    text = plus.focus_goal_text(A)
    check("النص فيه ١٥", "15" in text, text)
    check("فاضل ١٠", "فاضل <b>10</b>" in text, text)

    # ---------- وصل الهدف
    focus(A, 10)
    check("النهارده ٢٥", plus.focus_today(A) == 25, plus.focus_today(A))
    text = plus.focus_goal_text(A)
    check("النص بيقول وصلت", "وصلت هدفك" in text, text)

    # ---------- أيام وصل فيها الهدف
    focus(A, 30, (plus.today() - dt.timedelta(days=1)).isoformat())
    focus(A, 5, (plus.today() - dt.timedelta(days=2)).isoformat())
    hits, active = plus.focus_goal_hits(A)
    check("يومين عدّوا الهدف", hits == 2 and active == 3, (hits, active))
    text = plus.focus_goal_text(A)
    check("النص فيه عدد الأيام", "من" in text and "3" in text, text)

    # ---------- الأزرار
    kb = plus.focus_goal_kb(A)
    datas = [b.callback_data for row in kb.inline_keyboard for b in row]
    check("أزرار الأهداف", "px:fg:45" in datas and "px:fg:25" in datas, datas)

    # ---------- الأوامر
    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    check("الأمر /squad متسجل", any(c and "squad" in c for c in handlers), handlers)
    check("الأمر /fgoal متسجل", any(c and "fgoal" in c for c in handlers), handlers)

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات فريق الأسبوع وهدف التركيز ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
