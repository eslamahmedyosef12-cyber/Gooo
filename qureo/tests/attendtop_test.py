#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /attendtop (ترتيب الفصل في الحضور) + /pollhistory (أرشيف التصويتات)."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-atop-")
os.environ["DB_PATH"] = str(Path(TMP) / "t.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B = 8823021, 8823022


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    t = plus.today()
    for uid, name in ((A, "طالب أ"), (B, "طالب ب")):
        db.register_user(uid, name, "الثالث الثانوي", "الأزهر", "01000000060")
        db.touch_student(uid, name, name)

    # ---------- ١) مفيش حصص
    check("مفيش ترتيب", plus.attend_top() == [], plus.attend_top())
    txt = plus.attend_top_text()
    check("نص فاضي", "/attend" in txt, txt[:200])

    # ---------- ٢) حصص: أ حضر ٣ ورا بعض، ب حضر الأولى بس
    plus._ensure_attend()
    days = [t - dt.timedelta(days=4), t - dt.timedelta(days=3),
            t - dt.timedelta(days=2), t - dt.timedelta(days=1)]
    for i, d in enumerate(days):
        sess = d.isoformat() + " 08:00:00.000"
        if i == 0:
            plus._exec("INSERT OR REPLACE INTO px_attend(session,user_id,at) VALUES(?,?,?)",
                       (sess, B, sess))
        if i >= 1:
            plus._exec("INSERT OR REPLACE INTO px_attend(session,user_id,at) VALUES(?,?,?)",
                       (sess, A, sess))

    rows = plus.attend_top()
    check("٢ طلاب", len(rows) == 2, rows)
    check("أ الأول", rows[0]["uid"] == A, rows[0])
    check("سلسلة أ ٣", rows[0]["cur"] == 3, rows[0])
    check("سلسلة ب ٠", rows[1]["cur"] == 0, rows[1])
    check("أطول سلسلة ب ١", rows[1]["best"] == 1, rows[1])

    txt = plus.attend_top_text()
    check("النص فيه الأول", "طالب أ" in txt, txt[:400])
    check("النص فيه الميداليات", "\U0001F947" in txt, txt[:400])

    # ---------- ٣) أرشيف التصويتات
    check("مفيش تصويتات", plus.poll_history() == [], plus.poll_history())
    txt = plus.poll_history_text()
    check("نص فاضي", "/classvote" in txt, txt[:250])

    ok, _res = plus.poll_start("نراجع إيه؟", ["الوضوء", "الصلاة"])
    check("تصويت اتفتح", ok)
    plus.poll_vote(A, "1")
    plus.poll_vote(B, "2")
    plus.poll_vote(B, "1")  # يغيّر صوته للوضوء
    plus.poll_results_text(True)  # يقفله

    hist = plus.poll_history()
    check("تصويت واحد", len(hist) == 1, hist)
    h = hist[0]
    check("السؤال صح", h["question"] == "نراجع إيه؟", h)
    check("مقفول", h["closed"] is True, h)
    check("٢ أصوات", h["total"] == 2, h)
    check("الأعلى الوضوء", h["winner"] == "الوضوء", h)

    txt = plus.poll_history_text()
    check("النص فيه السؤال", "نراجع إيه؟" in txt, txt[:400])
    check("النص فيه الأعلى", "الأعلى" in txt, txt[:500])

    # ---------- ٤) الأوامر مسجلة
    names = set()
    for hd in plus.command_handlers():
        try:
            names.update(hd.commands)
        except Exception:  # noqa: BLE001
            pass
    check("أمر attendtop مسجل", "attendtop" in names)
    check("أمر pollhistory مسجل", "pollhistory" in names)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات ترتيب الحضور وأرشيف التصويتات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
