#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examcheckin و /duelsuggest في كوريو."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-ck-")
os.environ["DB_PATH"] = str(Path(TMP) / "ck.db")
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
    me = 8011
    for uid, name in ((me, "يوسف"), (8012, "سامي"), (8013, "منى")):
        plus.db.register_user(uid, name, "أولى ثانوي", "معهد", "0100000000%d" % (uid % 10))
        plus.db.touch_student(uid, name, name)

    d = plus.exam_checkin(me)
    check("اتسجل النهارده", d["added"] is True, d)
    check("السلسلة 1", d["streak"] == 1, d)
    d2 = plus.exam_checkin(me)
    check("مش بيتكرر", d2["added"] is False, d2)
    check("السلسلة لسه 1", d2["streak"] == 1, d2)

    # سلسلة ٣ أيام
    today_d = plus.today()
    plus.meta_set("%s:%d" % (plus.CHECKIN_KEY, me),
                  '{"days": ["%s", "%s", "%s"]}' % (
                      (today_d - dt.timedelta(days=1)).isoformat(),
                      (today_d - dt.timedelta(days=2)).isoformat(),
                      today_d.isoformat()))
    d = plus.exam_checkin(me)
    check("السلسلة 3", d["streak"] == 3, d)

    plus.set_level_exam(me, 3, (today_d + dt.timedelta(days=5)).isoformat())
    txt = plus.exam_checkin_text(me)
    check("النص فيه السلسلة", "سلسلتك" in txt, txt[:250])
    check("النص فيه الأيام الفاضلة", "فاضل" in txt, txt[:300])

    # duelsuggest
    rows, err = plus.duel_suggest(me)
    check("من غير إجابات بيقول", rows is None and "شوية أسئلة" in err, err)

    with plus.db.connection() as c:
        for i in range(1, 9):
            c.execute("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct) "
                      "VALUES(?,?,?,?)", (me, 1, i, 1 if i <= 6 else 0))
        for i in range(1, 9):
            c.execute("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct) "
                      "VALUES(?,?,?,?)", (8012, 1, i, 1 if i <= 6 else 0))
        for i in range(1, 9):
            c.execute("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct) "
                      "VALUES(?,?,?,?)", (8013, 1, i, 0))

    rows, err = plus.duel_suggest(me)
    check("لقى زميل قريب", bool(rows), rows)
    names = [r["name"] for r in rows]
    check("سامي موجود", "سامي" in names, names)
    check("منى مستبعدة (فرق كبير)", "منى" not in names, names)
    txt = plus.duel_suggest_text(me)
    check("النص فيه الدقة", "دقتك" in txt, txt[:200])
    check("النص فيه زميل", "سامي" in txt, txt[:300])

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات سجل المذاكرة واقتراح التحدي ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
