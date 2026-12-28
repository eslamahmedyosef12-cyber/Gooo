#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: بداية الأسبوع /weekstart + تأملات الفصل /classreflect (كوريو).

    python tests/weekstart_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-ws-")
os.environ["DB_PATH"] = str(Path(TMP) / "ws.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 401601
B = 401602


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "أشرف٦٤", "أولى ثانوي", "معهد", "01000000201")
    db.touch_student(A, "أشرف٦٤", "أشرف٦٤")
    db.register_user(B, "طلعت٦٤", "أولى ثانوي", "معهد", "01000000202")
    db.touch_student(B, "طلعت٦٤", "طلعت٦٤")

    t = plus.week_start_text(A)
    check("فيه العنوان", "بداية أسبوع" in t, t[:200])
    check("فيه الحصيلة", "حصيلة آخر ٧ أيام" in t, t[:300])
    check("فيه الاقتراح", "اقتراح الأسبوع" in t, t[:800])
    check("فيه دروس", "دروس" in t, t[:900])

    # بعد نشاط
    for i in range(4):
        plus._exec("INSERT INTO attempts(user_id, level, question, correct, created) "
                   "VALUES(?,?,?,?,?)",
                   (A, 1, "س", 1 if i < 3 else 0,
                    "%s 10:00:00" % (plus.today() - dt.timedelta(days=i)).isoformat()))
    plus.offline_add(A, 3, 60)
    plus.sleep_add(A, 7)

    t = plus.week_start_text(A)
    check("فيه الإجابات", "إجابات" in t, t[:400])
    check("فيه برّه البوت", "برّه البوت" in t, t[:600])
    check("فيه النوم", "نومك" in t, t[:700])

    # بطاقات كتير → اقتراح
    for i in range(25):
        plus._exec("INSERT OR REPLACE INTO px_srs(user_id,level,qidx,ease,interval_days,"
                   "reps,lapses,due) VALUES(?,?,?,2.5,1,1,0,?)",
                   (A, 1, i, plus.today().isoformat()))
    t = plus.week_start_text(A)
    check("اقتراح البطاقات", "/cardgoal" in t, t[:900])

    # تأملات الفصل
    t = plus.class_reflect_text()
    check("فيه العنوان", "تأملات الفصل" in t, t[:200])
    check("صفر كتبوا", "0" in t and "من" in t, t[:300])
    check("فيه أسماء اللي ما كتبوش", "أشرف٦٤" in t, t[:500])

    plus.set_reflection(A, "الأسبوع ده ذاكرت كويس ومحتاج أنظم وقت النوم")
    rows = plus.class_reflect_rows()
    check("طلابين", len(rows) == 2, rows)
    check("واحد كتب", len([r for r in rows if r["done"]]) == 1, rows)

    t = plus.class_reflect_text()
    check("فيه كتبوا", "كتبوا" in t, t[:400])
    check("فيه ١ من ٢", "1" in t and "2" in t, t[:400])

    h = plus.help_lines()
    check("الدليل فيه weekstart", "/weekstart" in h)
    check("الدليل فيه classreflect", "/classreflect" in h)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات بداية-الأسبوع ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
