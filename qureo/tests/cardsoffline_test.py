#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: راجعت بطاقاتك برّه البوت /cardsoffline + ليالي مش مسجلة /sleepmiss (كوريو).

    python tests/cardsoffline_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-cf2-")
os.environ["DB_PATH"] = str(Path(TMP) / "cf2.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 400901
B = 400902


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def add_card(uid, lv, qidx, reps=0, interval=0):
    plus._exec("INSERT OR REPLACE INTO px_srs(user_id,level,qidx,ease,interval_days,"
               "reps,lapses,due) VALUES(?,?,?,2.5,?,?,0,?)",
               (int(uid), int(lv), int(qidx), int(interval), int(reps),
                plus.today().isoformat()))


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "عمر٥٧", "أولى ثانوي", "معهد", "01000000131")
    db.touch_student(A, "عمر٥٧", "عمر٥٧")
    db.register_user(B, "زياد٥٧", "أولى ثانوي", "معهد", "01000000132")

    # مفيش بطاقات
    ok, msg = plus.cards_offline_done(A, 3)
    check("مفيش بطاقات", ok is False and "مفيش بطاقات" in msg, msg)
    check("حروف مرفوضة", plus.cards_offline_done(A, "س")[0] is False)
    check("صفر مرفوض", plus.cards_offline_done(A, 0)[0] is False)
    check("٩٩ مرفوض", plus.cards_offline_done(A, 99)[0] is False)

    pool = plus.mcq_pool(3)
    for k in range(4):
        add_card(A, pool[k][0], pool[k][1])
    check("٤ مستحقة", plus.srs_count(A) == 4, plus.srs_count(A))

    ok, msg = plus.cards_offline_done(A, 3)
    check("اتقدّمت ٣", ok and "3" in msg, msg)
    check("فاضل ١", plus.srs_count(A) == 1, plus.srs_count(A))
    check("الرسالة فيها الفاضل", "1" in msg, msg)

    # البطاقات اللي اتقدّمت اتبعدت
    due = plus.srs_due(A)
    check("واحدة بس مستحقة", len(due) == 1, due)

    ok, msg = plus.cards_offline_done(A, 5)
    check("خلصت", ok and "خلصت كل البطاقات" in msg, msg)
    check("صفر مستحق", plus.srs_count(A) == 0, plus.srs_count(A))

    # ليالي مش مسجلة
    missing = plus.sleep_missing(A, 7)
    check("٧ ليالي ناقصة", len(missing) == 7, missing)
    t = plus.sleep_missing_text(A, 7)
    check("فيه العنوان", "ليالي مش مسجلة" in t, t[:200])
    check("فيه العدد", "7" in t, t[:300])

    plus.sleep_add(A, 7.5)
    y = (plus.today() - dt.timedelta(days=1)).isoformat()
    plus.sleep_add(A, 8, day=y)
    missing = plus.sleep_missing(A, 7)
    check("فاضل ٥", len(missing) == 5, missing)
    check("مش فيه النهارده", plus.today().isoformat() not in missing, missing)

    plus.sleep_add(A, 7, day=(plus.today() - dt.timedelta(days=2)).isoformat())
    plus.sleep_add(A, 7, day=(plus.today() - dt.timedelta(days=3)).isoformat())
    plus.sleep_add(A, 7, day=(plus.today() - dt.timedelta(days=4)).isoformat())
    plus.sleep_add(A, 7, day=(plus.today() - dt.timedelta(days=5)).isoformat())
    plus.sleep_add(A, 7, day=(plus.today() - dt.timedelta(days=6)).isoformat())
    t = plus.sleep_missing_text(A, 7)
    check("كل الليالي", "مسجل كل الليالي" in t, t[:200])

    h = plus.help_lines()
    check("الدليل فيه cardsoffline", "/cardsoffline" in h)
    check("الدليل فيه sleepmiss", "/sleepmiss" in h)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات بطاقات-برّه-البوت ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
