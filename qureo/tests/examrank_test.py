#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examrank و /accdrop في كوريو."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-rk-")
os.environ["DB_PATH"] = str(Path(TMP) / "rk.db")
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "900001"

import plus  # noqa: E402

FAILS = []


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    plus.db.init_db()
    plus.ensure()
    me = 7801
    for uid, name in ((me, "يوسف"), (7802, "سامي"), (7803, "منى")):
        plus.db.register_user(uid, name, "أولى ثانوي", "معهد", "0100000000%d" % (uid % 10))
        plus.db.touch_student(uid, name, name)

    ok, msg = plus.exam_rank(me, 3)
    check("من غير نتايج بيقول", not ok and "مفيش نتايج" in msg, msg[:120])

    plus.real_exam_add(me, 3, 15, 20)
    plus.real_exam_add(7802, 3, 18, 20)
    plus.real_exam_add(7803, 3, 12, 20)

    ok, msg = plus.exam_rank(me, 3)
    check("الترتيب اتحسب", ok and "من 3" in msg, msg[:200])
    check("ترتيبك التاني", "ترتيبك: <b>2</b>" in msg, msg[:200])
    check("نتيجتك 75", "75%" in msg, msg[:200])
    check("فيه المتوسط", "متوسط" in msg, msg[:200])

    ok, msg = plus.exam_rank(me, 9)
    check("مستوى من غير نتايج", not ok, msg[:100])

    rows = plus.acc_drop(me)
    check("من غير تمرين بيرجع فاضي", rows == [], rows)
    txt = plus.acc_drop_text(me)
    check("النص بيقول محتاج تمرين", "محتاج تمرين" in txt, txt[:140])

    old = (plus.today() - dt.timedelta(days=20)).isoformat()
    new = plus.today().isoformat()
    with plus.db.connection() as c:
        for i in range(1, 5):
            c.execute("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct,answered_at) "
                      "VALUES(?,?,?,?,?)", (me, 3, i, 1, old))
        for i in range(5, 9):
            c.execute("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct,answered_at) "
                      "VALUES(?,?,?,?,?)", (me, 3, i, 0, new))
    rows = plus.acc_drop(me)
    check("فيه صف للمستوى", any(r["lv"] == 3 for r in rows), rows)
    r3 = [r for r in rows if r["lv"] == 3][0]
    check("الأقدم 100%", int(round(r3["op"])) == 100, r3)
    check("الأحدث 0%", int(round(r3["rp"])) == 0, r3)
    check("فيه نزول", r3["delta"] is not None and r3["delta"] < 0, r3)
    txt = plus.acc_drop_text(me)
    check("بيقول النزول", "مستوى 3" in txt and "أكبر نزول" in txt, txt[:300])

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات الترتيب ونزول الدقة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
