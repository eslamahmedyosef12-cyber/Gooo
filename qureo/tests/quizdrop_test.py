#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /quizdrop + /mistakefresh في كوريو."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-qd2-")
os.environ["DB_PATH"] = str(Path(TMP) / "qd2.db")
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
    uid = 8801
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")
    t = plus.today()

    # ---------- 1) كتر الأسئلة ودقتك
    txt = plus.quiz_drop_text(uid)
    check("من غير بيانات بيقول", "/daily" in txt, txt[:160])

    with plus.db.connection() as c:
        # يوم كتير: ١٠ أسئلة، ٥ صح = 50%
        for i in range(1, 11):
            c.execute("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct,answered_at) "
                      "VALUES(?,?,?,?,?)",
                      (uid, 1, i, 1 if i <= 5 else 0,
                       (t - dt.timedelta(days=1)).isoformat() + " 10:00:00"))
        # يوم قليل: سؤالين، ٢ صح = 100%
        for i in range(11, 13):
            c.execute("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct,answered_at) "
                      "VALUES(?,?,?,?,?)",
                      (uid, 1, i, 1, (t - dt.timedelta(days=2)).isoformat() + " 10:00:00"))

    rows = plus.quiz_drop_rows(uid)
    check("يومين", len(rows) == 2, len(rows))
    check("الأقل الأول", rows[0]["n"] == 2, rows)
    txt = plus.quiz_drop_text(uid)
    check("النص فيه دقة", "دقة" in txt, txt[:400])
    check("النص فيه تحذير أو تحسن", ("بتنزل" in txt) or ("أعلى" in txt) or ("ثابتة" in txt),
          txt[:400])

    # ---------- 2) أخطاء جديدة
    txt = plus.mistake_fresh_text(uid)
    check("من غير أخطاء بيقول", "مفيش أخطاء" in txt, txt[:160])

    with plus.db.connection() as c:
        for qi in (1, 2, 3):
            c.execute("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
                      "VALUES(?,?,?,?,?,?)",
                      (uid, 2, qi, 1, 0, (t - dt.timedelta(days=1)).isoformat()))
        c.execute("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
                  "VALUES(?,?,?,?,?,?)",
                  (uid, 3, 1, 1, 0, (t - dt.timedelta(days=10)).isoformat()))

    d = plus.mistake_fresh(uid)
    check("٣ جديدة", d["new"] == 3, d)
    check("١ قديمة", d["old"] == 1, d)
    txt = plus.mistake_fresh_text(uid)
    check("النص فيه زادت", "زادت" in txt, txt[:400])
    check("النص فيه المستوى", "مستوى 2" in txt, txt[:400])

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات كتر الأسئلة والأخطاء الجديدة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
