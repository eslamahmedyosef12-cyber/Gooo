#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: تأملك الأسبوعي /reflect + /reflections + /reflectstreak (كوريو).

    python tests/reflect_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-rf-")
os.environ["DB_PATH"] = str(Path(TMP) / "rf.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 401201
B = 401202


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def add_attempt(uid, correct, day):
    plus._exec("INSERT INTO attempts(user_id, level, question, correct, created) "
               "VALUES(?,?,?,?,?)", (int(uid), 1, "س", int(correct), "%s 10:00:00" % day))


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "ياسر٦٠", "أولى ثانوي", "معهد", "01000000161")
    db.touch_student(A, "ياسر٦٠", "ياسر٦٠")
    db.register_user(B, "حاتم٦٠", "أولى ثانوي", "معهد", "01000000162")

    # فاضي
    t = plus.reflections_text(A)
    check("مفيش تأملات", "لسه ما كتبتش" in t, t[:200])
    s = plus.reflect_streak(A)
    check("سلسلة صفر", s["cur"] == 0 and s["best"] == 0, s)
    t = plus.reflect_streak_text(A)
    check("مفيش سلسلة", "لسه ما سجلتش" in t, t[:200])

    # نص قصير مرفوض
    ok, msg = plus.set_reflection(A, "تمام")
    check("قصير مرفوض", ok is False, msg)

    ok, msg = plus.set_reflection(A, "الأسبوع ده ذاكرت كويس بس محتاج أنظم وقتي")
    check("اتسجل", ok and "سجلت" in msg, msg)
    rows = plus.reflection_rows(A)
    check("سطر واحد", len(rows) == 1, rows)
    check("الأسبوع صح", rows[0]["week"] == plus.week_key(), rows[0])

    # تعديل نفس الأسبوع
    ok, msg = plus.set_reflection(A, "نسخة محدثة من تأمل الأسبوع ده")
    check("اتحدّث", ok and "اتحدّث" in msg, msg)
    check("لسه سطر", len(plus.reflection_rows(A)) == 1, plus.reflection_rows(A))

    # أسابيع قديمة
    base = plus.today()
    w1 = plus.week_key(base - dt.timedelta(days=7))
    w2 = plus.week_key(base - dt.timedelta(days=14))
    plus.set_reflection(A, "أسبوع صعب ومذاكرة قليلة", week=w1)
    plus.set_reflection(A, "أسبوع كويس خلصت فيه كتير", week=w2)

    # إجابات في أسبوع معيّن
    monday = base - dt.timedelta(days=base.weekday() + 7)
    add_attempt(A, 1, monday.isoformat())
    add_attempt(A, 0, monday.isoformat())

    t = plus.reflections_text(A)
    check("فيه العنوان", "تأملاتك الأسبوعية" in t, t[:200])
    check("فيه متسجل", "سجلت تأمل الأسبوع ده" in t, t[:300])
    check("فيه الأسابيع", w1 in t and w2 in t, t[:900])
    check("فيه إجابات الأسبوع", "2 إجابة" in t, t[:900])
    check("فيه الدقة", "50%" in t, t[:900])

    # السلسلة
    s = plus.reflect_streak(A)
    check("سلسلة ٣", s["cur"] == 3, s)
    check("أطول ٣", s["best"] == 3, s)

    t = plus.reflect_streak_text(A)
    check("فيه السلسلة", "3" in t, t[:300])
    check("فيه متسجل", "متسجل" in t, t[:400])

    # حد تاني
    check("حد تاني فاضي", plus.reflect_streak(B)["cur"] == 0)

    # حذف الأسبوع الحالي يكسر السلسلة لسطرين
    plus._exec("DELETE FROM px_reflect WHERE user_id=? AND week=?", (A, plus.week_key()))
    s = plus.reflect_streak(A)
    check("سلسلة ٢ من اللي فات", s["cur"] == 2, s)

    h = plus.help_lines()
    check("الدليل فيه reflect", "/reflect" in h)
    check("الدليل فيه reflectstreak", "/reflectstreak" in h)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات التأمل-الأسبوعي ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
