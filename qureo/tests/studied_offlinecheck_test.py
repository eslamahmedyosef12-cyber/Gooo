#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /studied (مذاكرة درس في خطوة) + /offlinecheck (أيام من غير تسجيل) — كوريو.

    python tests/studied_offlinecheck_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-soc-")
os.environ["DB_PATH"] = str(Path(TMP) / "soc.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 371901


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

    # ---------- ١) /studied: صيغة غلط
    ok, msg = plus.studied_one(U, "كلام", "1", None)
    check("studied: أرقام غلط", ok is False, msg)
    check("studied: الرسالة بتوضح", "/studied 3 2 45" in msg, msg)
    ok, msg = plus.studied_one(U, "1", "999", None)
    check("studied: درس مش موجود", ok is False, msg)
    ok, msg = plus.studied_one(U, "1", "1", "كلام")
    check("studied: دقايق غلط", ok is False, msg)

    # ---------- ٢) /studied: نجاح
    ok, msg = plus.studied_one(U, "1", "1", "45")
    check("studied: نجح", ok is True, msg)
    check("studied: فيه الدرس", "م1 · درس 1" in msg, msg)
    check("studied: فيه الدقايق", "45" in msg, msg)
    seen = db.lessons_seen_all(U) or {}
    check("studied: الدرس اتعلّم", int(seen.get(1, 0)) >= 1, seen)
    mins = plus._scalar("SELECT COALESCE(SUM(minutes),0) FROM px_offline WHERE user_id=? "
                        "AND level=1", (U,))
    check("studied: الدقايق اتسجلت", int(mins or 0) == 45, mins)

    # ---------- ٣) /studied: من غير دقايق
    ok, msg = plus.studied_one(U, "1", "2", None)
    check("studied: من غير دقايق نجح", ok is True, msg)
    mins = plus._scalar("SELECT COALESCE(SUM(minutes),0) FROM px_offline WHERE user_id=? "
                        "AND level=1", (U,))
    check("studied: الدقايق زي ما هي", int(mins or 0) == 45, mins)

    # ---------- ٤) offlinecheck: مفيش نشاط
    txt = plus.offline_gap_text(U, 14)
    check("check: فيه العنوان", "من غير تسجيل مذاكرة" in txt, txt[:200])
    check("check: مفيش أيام", "تمام" in txt, txt[:300])

    # ---------- ٥) offlinecheck: يوم فيه أسئلة من غير تسجيل
    d1 = (t - dt.timedelta(days=2)).isoformat()
    d2 = (t - dt.timedelta(days=3)).isoformat()
    plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct,answered_at) "
               "VALUES(?,?,?,?,?)", (U, 2, 0, 1, "%s 10:00:00" % d1))
    plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct,answered_at) "
               "VALUES(?,?,?,?,?)", (U, 2, 1, 1, "%s 11:00:00" % d2))
    plus._exec("INSERT INTO px_offline(user_id,level,minutes,src,day) VALUES(?,?,?,?,?)",
               (U, 2, 20, "الكتاب", d1))
    rows = plus.offline_gap_rows(U, 14)
    check("check: يوم واحد فاضل", rows == [d2], rows)
    txt = plus.offline_gap_text(U, 14)
    check("check: فيه العدد", "أيام فيها أسئلة ومفيش عليها دقايق برّه البوت: <b>1</b>" in txt,
          txt[:400])
    check("check: فيه اليوم", d2 in txt, txt[:500])
    check("check: فيه أمر التسجيل", "/offline 3 45" in txt, txt[:600])

    # ---------- ٦) الأوامر متسجلة
    cbs = [getattr(h, "callback", None) for h in plus.command_handlers()]
    check("أمر studied متسجل", plus.cmd_studied in cbs, "")
    check("أمر offlinecheck متسجل", plus.cmd_offlinecheck in cbs, "")

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
