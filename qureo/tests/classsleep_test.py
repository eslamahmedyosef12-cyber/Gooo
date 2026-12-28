#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: نوم الفصل /classsleep + سلسلة المذاكرة برّه /offlinestreak (كوريو).

    python tests/classsleep_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-cs-")
os.environ["DB_PATH"] = str(Path(TMP) / "cs.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 401701
B = 401702
C = 401703


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "سعد٦٥"), (B, "مجد٦٥"), (C, "علي٦٥")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "0100000%04d" % (uid % 10000))
        db.touch_student(uid, name, name)

    # مفيش تسجيلات
    rows = plus.class_sleep_rows(7)
    check("٣ طلاب", len(rows) == 3, rows)
    check("كله صفر", all(r["n"] == 0 for r in rows), rows)
    t = plus.class_sleep_text()
    check("مفيش مسجلين", "مفيش طالب سجّل نومه" in t, t[:200])

    # تسجيلات
    plus.sleep_add(A, 5)
    plus.sleep_add(B, 8)
    plus.sleep_add(B, 8, day=(plus.today() - dt.timedelta(days=1)).isoformat())

    rows = plus.class_sleep_rows(7)
    by = {r["uid"]: r for r in rows}
    check("A ليلة", by[A]["n"] == 1, by[A])
    check("A ٥ ساعات", by[A]["avg"] == 5.0, by[A])
    check("B ليلتين", by[B]["n"] == 2, by[B])
    check("B ٨ ساعات", by[B]["avg"] == 8.0, by[B])
    check("C صفر", by[C]["n"] == 0, by[C])

    t = plus.class_sleep_text()
    check("فيه العنوان", "نوم الفصل" in t, t[:200])
    check("فيه العدد", "2" in t and "3" in t, t[:400])
    check("فيه التحذير", "أقل من ٦" in t, t[:700])
    check("فيه اللي ما سجلوش", "ما سجلوش نوم" in t, t[:800])

    # سلسلة المذاكرة برّه
    s = plus.offline_streak(A)
    check("مفيش سلسلة", s["cur"] == 0 and s["best"] == 0, s)
    t = plus.offline_streak_text(A)
    check("نص فاضي", "لسه ما سجلتش" in t, t[:200])

    plus.offline_add(A, 3, 30)
    s = plus.offline_streak(A)
    check("سلسلة ١", s["cur"] == 1, s)

    plus.offline_add(A, 3, 20, day=(plus.today() - dt.timedelta(days=1)).isoformat())
    plus.offline_add(A, 4, 20, day=(plus.today() - dt.timedelta(days=2)).isoformat())
    s = plus.offline_streak(A)
    check("سلسلة ٣", s["cur"] == 3, s)
    check("أطول ٣", s["best"] == 3, s)

    t = plus.offline_streak_text(A)
    check("فيه السلسلة", "3" in t, t[:300])
    check("فيه التشجيع", "كمّل النهارده" in t, t[:400])

    # فجوة تكسر السلسلة
    plus._exec("DELETE FROM px_offline WHERE user_id=? AND day=?", (A, plus.today().isoformat()))
    s = plus.offline_streak(A)
    check("من إمبارح", s["cur"] == 2, s)

    h = plus.help_lines()
    check("الدليل فيه classsleep", "/classsleep" in h)
    check("الدليل فيه offlinestreak", "/offlinestreak" in h)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات نوم-الفصل ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
