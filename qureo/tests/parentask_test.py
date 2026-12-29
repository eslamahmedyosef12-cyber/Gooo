#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examhelp و /parentask في كوريو."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-ph-")
os.environ["DB_PATH"] = str(Path(TMP) / "ph.db")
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
    uid = 8051
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")
    td = plus.today()

    txt = plus.exam_help_text()
    check("فيه المسار", "مسار الامتحان" in txt, txt[:100])
    for cmd in ("/examdate", "/examwarm", "/examcheck", "/examdone", "/realexam",
                "/examreport", "/examsheet"):
        check("فيه %s" % cmd, cmd in txt, txt[:800])

    rows = plus.parent_ask(uid)
    check("٣ أسئلة", len(rows) == 3, rows)
    check("فيه سؤال الامتحان", any("امتحانك الجاي" in r["q"] for r in rows), rows)
    check("فيه سؤال المذاكرة", any("ذاكرت" in r["q"] for r in rows), rows)
    txt = plus.parent_ask_text(uid)
    check("النص فيه الأسئلة", "امتحانك الجاي" in txt, txt[:300])
    check("النص فيه مفيش موعد", "مفيش موعد" in txt, txt[:400])

    plus.set_level_exam(uid, 3, (td + dt.timedelta(days=6)).isoformat())
    with plus.db.connection() as c:
        for i in range(1, 4):
            c.execute("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered) "
                      "VALUES(?,?,?,?,0)", (uid, 3, i, 2))
    plus.exam_checkin(uid)

    rows = plus.parent_ask(uid)
    check("بيقول موعد الامتحان", any("بعد 6 يوم" in r["a"] for r in rows), rows)
    check("بيقول عدد الأخطاء", any("غلطة في مستوى" in r["a"] for r in rows), rows)
    check("بيقول السلسلة", any("1 يوم" in r["a"] for r in rows), rows)
    txt = plus.parent_ask_text(uid)
    check("النص فيه الإجابات", "الإجابة من بياناته" in txt, txt[:500])

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات مسار الامتحان وأسئلة الأهل ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
