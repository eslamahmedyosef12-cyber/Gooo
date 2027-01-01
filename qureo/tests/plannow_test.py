#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /plannow (خطة الـ٢٠ دقيقة) + /timer (مؤقت مذاكرة) — كوريو.

    python tests/plannow_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-pn-")
os.environ["DB_PATH"] = str(Path(TMP) / "pn.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 389701


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "يوسف", "تالتة ثانوي", "معهد", "01000000024")
    db.touch_student(U, "يوسف", "يوسف")
    t = plus.today()

    # ---------- ١) خطة من غير مستحق
    steps = plus.plan_now_steps(U)
    check("١ خطوة واحدة على الأقل", len(steps) >= 1, steps)
    txt = plus.plan_now_text(U)
    check("١ عنوان", "خطة الـ20 دقيقة" in txt, txt)
    check("١ أمر", "<code>" in txt, txt)

    # ---------- ٢) خطة بمستحق
    plus.db.mark_lesson(U, 1, 1)
    plus._exec("UPDATE lesson_progress SET seen_at=? WHERE user_id=?",
               ((t - dt.timedelta(days=10)).isoformat(), U))
    plus._exec("INSERT OR REPLACE INTO exercise_marks(user_id, level, lesson, ex_index, mark, ts) "
               "VALUES (?,?,?,?,?,?)", (U, 1, 2, 0, "review", t.isoformat()))
    plus._exec("INSERT OR REPLACE INTO px_srs(user_id, level, qidx, due, reps) VALUES (?,?,?,?,?)",
               (U, 1, 0, (t - dt.timedelta(days=1)).isoformat(), 0))
    steps = plus.plan_now_steps(U)
    cmds = [s2["cmd"] for s2 in steps]
    check("٢ فيه مراجعة", "/lessonreview" in cmds, cmds)
    check("٢ فيه تمارين", "/exreview" in cmds, cmds)
    check("٢ فيه بطاقات", "/cards" in cmds, cmds)
    check("٢ ٣ خطوات", len(steps) == 3, steps)

    # ---------- ٣) المؤقت: مفيش حاجة شغالة
    check("٣ مش شغال", plus.timer_state(U) is None, plus.timer_state(U))
    check("٣ نص", "مش شغال" in plus.timer_text(U), plus.timer_text(U))
    mins, msg = plus.timer_stop(U)
    check("٣ إيقاف من غير بداية", mins is None and "/timer start" in msg, msg)

    # ---------- ٤) المؤقت بيبدأ وبيقف
    ok, msg = plus.timer_start(U)
    check("٤ بدأ", ok is True, msg)
    check("٤ شغال", plus.timer_state(U) is not None, plus.timer_state(U))
    check("٤ مكرر مرفوض", plus.timer_start(U)[0] is False, plus.timer_start(U))
    check("٤ نص شغال", "شغال من" in plus.timer_text(U), plus.timer_text(U))
    # نرجع البداية ٧ دقايق لورا
    st = plus.timer_state(U)
    st["start"] = (dt.datetime.now() - dt.timedelta(minutes=7)).isoformat(timespec="seconds")
    plus.meta_set("timer:%d" % U, __import__("json").dumps(st))
    mins, msg = plus.timer_stop(U)
    check("٤ اتسجلت", mins == 7, (mins, msg))
    check("٤ النص", "7" in msg, msg)
    check("٤ وقف", plus.timer_state(U) is None, plus.timer_state(U))
    check("٤ دقايق النهارده", plus.timer_today(U) == 7, plus.timer_today(U))

    # ---------- ٥) الأوامر متسجلة
    names = [c for h in plus.command_handlers() for c in h.commands]
    for c in ("plannow", "timer"):
        check("أمر %s متسجل" % c, c in names, names[-6:])
    h = plus.help_lines()
    for c in ("/plannow", "/timer"):
        check("الدليل فيه %s" % c, c in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
