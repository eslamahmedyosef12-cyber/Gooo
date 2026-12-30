#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /goalauto (هدف أسبوعي مقترح) + /classvote (تصويت الفصل)."""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-goal-")
os.environ["DB_PATH"] = str(Path(TMP) / "t.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
UID = 8819014
U2 = 8819015


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(UID, "طالب هدف", "الثالث الثانوي", "الأزهر", "01000000020")
    db.touch_student(UID, "طالب هدف", "طالب هدف")
    ds = plus.today().isoformat()

    # ---------- ١) مفيش بيانات
    g = plus.goal_auto(UID)
    check("مفيش أسئلة", g["q"] == 0, g)
    txt = plus.goal_auto_text(UID)
    check("نص فاضي", "/daily" in txt, txt[:200])

    # ---------- ٢) أداء أسبوعي: ٣٠ سؤال في ٣ أسابيع، ٢٤ صح
    for i in range(30):
        plus._exec("INSERT INTO attempts(user_id,level,question,correct,created) "
                   "VALUES(?,?,?,?,?)", (UID, 1, "س%d" % i, 1 if i < 24 else 0,
                                         ds + " 10:00:00"))
    plus._exec("INSERT INTO px_mock(user_id,picked,answers,started,deadline,state,score,total) "
               "VALUES(?,?,?,?,?,?,?,?)",
               (UID, "[]", "{}", ds + " 11:00:00", ds + " 11:10:00", "done", 8, 10))

    g = plus.goal_auto(UID)
    check("٣٠ سؤال", g["q"] == 30, g)
    check("دقة ٨٠", g["acc"] == 80, g)
    check("١٠ في الأسبوع", g["per_week"] == 10, g)
    check("هدف ١١ (+١٠٪)", g["q_goal"] == 11, g)
    check("محاكاة واحدة أسبوعيًا", g["mock_week"] == 1, g)
    check("هدف محاكاة ٢", g["mock_goal"] == 2, g)

    txt = plus.goal_auto_text(UID)
    check("النص فيه المقترح", "المقترح" in txt, txt[:400])
    check("النص فيه الهدف", "11" in txt, txt[:400])

    # ---------- ٣) دقة واطية → زيادة أقل + تحذير
    for i in range(20):
        plus._exec("INSERT INTO attempts(user_id,level,question,correct,created) "
                   "VALUES(?,?,?,?,?)", (UID, 1, "غ%d" % i, 0, ds + " 12:00:00"))
    g = plus.goal_auto(UID)
    check("دقة ٤٨", g["acc"] == 48, g)
    check("الزيادة ٥٪", g["step"] == 5, g)
    txt = plus.goal_auto_text(UID)
    check("النص فيه تحذير الدقة", "خلّي هدفك في الدقة" in txt, txt[:600])

    # ---------- ٤) تصويت الفصل
    check("مفيش تصويت", plus.poll_active() is None)
    ok, msg = plus.poll_start("", ["أ"])
    check("سؤال فاضي مرفوض", not ok, msg)
    ok2, msg2 = plus.poll_start("نراجع إيه؟", ["الوضوء"])
    check("خيار واحد مرفوض", not ok2, msg2)

    ok3, res = plus.poll_start("نراجع إيه؟", ["الوضوء", "الصلاة", "الزكاة"])
    check("التصويت اتفتح", ok3, res)
    p = plus.poll_active()
    check("٣ خيارات", len(p["options"]) == 3, p)
    check("السؤال صح", p["question"] == "نراجع إيه؟", p)

    ok4, m4 = plus.poll_vote(UID, "2")
    check("صوت الطالب الأول", ok4 and "الصلاة" in m4, m4)
    db.register_user(U2, "طالب تاني", "الثالث الثانوي", "الأزهر", "01000000021")
    db.touch_student(U2, "طالب تاني", "طالب تاني")
    plus.poll_vote(U2, "2")
    plus.poll_vote(U2, "1")  # تغيير الصوت

    bad, _ = plus.poll_vote(UID, "9")
    check("خيار غلط مرفوض", not bad)

    r = plus.poll_results()
    check("٣ أصوات", r["total"] == 2, r)
    check("الصلاة ١", r["counts"][1] == 1, r["counts"])
    check("الوضوء ١", r["counts"][0] == 1, r["counts"])

    txt = plus.poll_results_text(True)
    check("النص فيه النتايج", "نتايج التصويت" in txt, txt[:300])
    check("النص فيه اتقفل", "اتقفل" in txt, txt[:500])
    check("التصويت اتقفل فعلًا", plus.poll_active() is None)

    # ---------- ٥) الأوامر مسجلة
    names = set()
    for h in plus.command_handlers():
        try:
            names.update(h.commands)
        except Exception:  # noqa: BLE001
            pass
    for c in ("goalauto", "classvote", "vote", "voteresults"):
        check("أمر %s مسجل" % c, c in names)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات الهدف المقترح وتصويت الفصل ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
