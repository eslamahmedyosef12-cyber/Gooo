#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /quizstreak + /notesweek في كوريو."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-qs-")
os.environ["DB_PATH"] = str(Path(TMP) / "qs.db")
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
    uid = 9001
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")
    t = plus.today()

    # ---------- 1) سلسلة التمرين
    txt = plus.quiz_streak_text(uid)
    check("من غير تمرين بيقول", "/daily" in txt, txt[:160])

    with plus.db.connection() as c:
        # ٣ أيام ورا بعض (النهاردة وأمس وقبل أمس)
        for ago in (0, 1, 2):
            c.execute("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct,answered_at) "
                      "VALUES(?,?,?,?,?)",
                      (uid, 1, ago + 1, 1,
                       (t - dt.timedelta(days=ago)).isoformat() + " 10:00:00"))
        # ويوم قديم منفصل
        c.execute("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct,answered_at) "
                  "VALUES(?,?,?,?,?)",
                  (uid, 1, 99, 1, (t - dt.timedelta(days=20)).isoformat() + " 10:00:00"))

    d = plus.quiz_streak(uid)
    check("سلسلة ٣", d["cur"] == 3, d)
    check("أطول ٣", d["best"] == 3, d)
    check("٤ أيام", d["days"] == 4, d)
    txt = plus.quiz_streak_text(uid)
    check("النص فيه السلسلة", "سلسلتك الحالية" in txt, txt[:300])
    check("النص فيه ٣", "3" in txt, txt[:300])

    # ---------- 2) ملاحظات الأسبوع
    txt = plus.notes_week_text(uid)
    check("من غير ملاحظات بيقول", "/note 2" in txt, txt[:200])

    with plus.db.connection() as c:
        for i in range(3):
            c.execute("INSERT INTO px_notes(user_id,level,body,ts) VALUES(?,?,?,?)",
                      (uid, 2, "ملاحظة %d" % i, t.isoformat() + " 09:00:00"))

    rows = plus.notes_week_rows(uid)
    check("٦ أسابيع", len(rows) == 6, len(rows))
    check("الأسبوع ده ٣", rows[0]["n"] == 3, rows[0])
    txt = plus.notes_week_text(uid)
    check("النص فيه ٣", "3" in txt, txt[:400])
    check("النص فيه إجمالي أو زيادة", ("إجمالي" in txt) or ("أكتر" in txt), txt[:500])

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات سلسلة التمرين وملاحظات الأسبوع ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
