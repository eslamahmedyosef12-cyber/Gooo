#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /quizweek + /levelcsv في كوريو."""
import csv
import datetime as dt
import io as _io
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-qw-")
os.environ["DB_PATH"] = str(Path(TMP) / "qw.db")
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
    uid = 9501
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")
    t = plus.today()

    # ---------- 1) التمرين أسبوع بأسبوع
    txt = plus.quiz_week_text(uid)
    check("من غير تمرين بيقول", "/daily" in txt, txt[:160])

    with plus.db.connection() as c:
        for i in range(1, 7):
            c.execute("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct,answered_at) "
                      "VALUES(?,?,?,?,?)",
                      (uid, 1, i, 1 if i <= 3 else 0, t.isoformat() + " 10:00:00"))
        for i in range(10, 13):
            c.execute("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct,answered_at) "
                      "VALUES(?,?,?,?,?)",
                      (uid, 1, i, 1, (t - dt.timedelta(days=9)).isoformat() + " 10:00:00"))

    rows = plus.quiz_week_rows(uid)
    check("٦ أسابيع", len(rows) == 6, len(rows))
    check("الأسبوع ده ٦", rows[0]["n"] == 6, rows[0])
    check("دقة 50", int(round(rows[0]["acc"])) == 50, rows[0])
    check("اللي فات ٣", rows[1]["n"] == 3, rows[1])
    txt = plus.quiz_week_text(uid)
    check("النص فيه زيادة", "أكتر من اللي فات" in txt, txt[:500])

    # ---------- 2) ملف المستويات
    blob = plus.levels_csv(uid)
    rows = list(csv.reader(_io.StringIO(blob.decode("utf-8-sig"))))
    check("هيدر", rows[0][0] == "level" and rows[0][-1] == "open_mistakes", rows[0])
    check("فيه صفوف", len(rows) > 1, len(rows))
    lv1 = [r for r in rows[1:] if r[0] == "1"]
    check("مستوى ١ موجود", bool(lv1), rows[1:3])
    check("فيه إجابات ٩", lv1 and int(lv1[0][3]) >= 9, lv1)

    cmds = [getattr(h, "commands", None) for h in plus.command_handlers()]
    check("أمر quizweek متسجل", any(c and "quizweek" in c for c in cmds), cmds[:5])
    check("أمر levelcsv متسجل", any(c and "levelcsv" in c for c in cmds), cmds[:5])

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات التمرين الأسبوعي وملف المستويات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
