#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /streaks (كل السلاسل) + /confdrop (ثقتك اللي نزلت) — كوريو.

    python tests/streaks_confdrop_test.py
"""
import datetime as dt
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-sc-")
os.environ["DB_PATH"] = str(Path(TMP) / "sc.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 371801


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "يوسف", "تالتة ثانوي", "معهد", "01000000001")
    db.touch_student(U, "يوسف", "يوسف")
    t = plus.today()

    # ---------- ١) السلاسل: طالب جديد
    txt = plus.streaks_text(U)
    check("سلاسل: فيه العنوان", "كل سلاسلك" in txt, txt[:200])
    check("سلاسل: فيه سلسلة النشاط", "سلسلة النشاط" in txt, txt[:500])
    check("سلاسل: عدد السلاسل", "سلاسل شغالة:" in txt, txt[-300:])

    # ---------- ٢) السلاسل: نشاط
    plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct,answered_at) "
               "VALUES(?,?,?,?,?)", (U, 3, 0, 1, "%s 10:00:00" % t.isoformat()))
    db.mark_lesson(U, 3, 1)
    rows = plus.streaks_rows(U)
    check("سلاسل: صفوف موجودة", len(rows) >= 2, rows)
    labels = [r["label"] for r in rows]
    check("سلاسل: فيها التمرين", "سلسلة التمرين" in labels, labels)
    txt = plus.streaks_text(U)
    check("سلاسل: التمرين ١", "سلسلة التمرين — <b>1</b>" in txt, txt[:500])

    # ---------- ٣) ثقتك نزلت: مفيش تاريخ
    txt = plus.conf_drop_text(U, 30)
    check("نزول: فيه العنوان", "دروس ثقتك نزلت" in txt, txt[:200])
    check("نزول: مفيش نزول", "مفيش نزول" in txt, txt[:300])

    # ---------- ٤) ثقتك نزلت: تاريخ نزول
    ok, msg = plus.set_lesson_conf(U, 3, 1, 4)
    check("تقييم أول", ok is True, msg)
    hist = plus.conf_hist(U)
    hist = [{"d": (t - dt.timedelta(days=5)).isoformat(), "lv": 3, "ls": 1, "s": 4}]
    plus.meta_set(plus.CONF_H_PREFIX % int(U), json.dumps(hist, ensure_ascii=False))
    ok, msg = plus.set_lesson_conf(U, 3, 1, 2)
    check("تقييم تاني", ok is True, msg)
    rows = plus.conf_drop_rows(U, 30)
    check("نزول: صف واحد", len(rows) == 1, rows)
    check("نزول: من ٤ لـ ٢", rows[0]["from"] == 4 and rows[0]["to"] == 2, rows[0])
    txt = plus.conf_drop_text(U, 30)
    check("نزول: فيه النسبة", "4/٥ → 2/٥" in txt, txt[:400])
    check("نزول: فيه العدد", "عدد الدروس اللي نزلت: <b>1</b>" in txt, txt[-300:])
    check("نزول: فيه أمر المراجعة", "/lessonrecap 3 1" in txt, txt[:500])

    # ---------- ٥) ثقتك نزلت: تحسن مش نزول
    ok, msg = plus.set_lesson_conf(U, 3, 1, 5)
    check("تقييم تالت", ok is True, msg)
    rows = plus.conf_drop_rows(U, 30)
    check("نزول: مفيش بعد التحسن", rows == [], rows)

    # ---------- ٦) الأوامر متسجلة
    cbs = [getattr(h, "callback", None) for h in plus.command_handlers()]
    check("أمر streaks متسجل", plus.cmd_streaks in cbs, "")
    check("أمر confdrop متسجل", plus.cmd_confdrop in cbs, "")

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
