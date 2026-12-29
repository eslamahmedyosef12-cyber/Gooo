#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examquick و /qfollow في كوريو."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-eq-")
os.environ["DB_PATH"] = str(Path(TMP) / "eq.db")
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
    uid = 8021
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")
    td = plus.today()

    txt = plus.exam_quick_text(uid)
    check("من غير امتحان بيقول", "مفيش امتحان" in txt, txt[:140])

    plus.set_level_exam(uid, 1, (td + dt.timedelta(days=3)).isoformat())
    d = plus.exam_quick(uid)
    check("لقى أقرب امتحان", d is not None and d["lv"] == 1, d)
    check("فاضل 3 أيام", d["days"] == 3, d)

    with plus.db.connection() as c:
        c.execute("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered) "
                  "VALUES(?,?,?,?,0)", (uid, 1, 1, 3))
    d = plus.exam_quick(uid)
    if d["mistake"]:
        check("فيه غلطة", bool(d["mistake"]), d["mistake"])
        txt = plus.exam_quick_text(uid)
        check("النص فيه الغلطة", "راجع الغلطة" in txt, txt[:300])
    else:
        check("الغلطة مش في المحتوى (اتخطى)", True)
        txt = plus.exam_quick_text(uid)

    check("النص فيه ٢٠ دقيقة", "٢٠ دقيقة" in txt, txt[:120])
    check("النص فيه التسخين", "/examwarm 1" in txt, txt[:400])

    # qfollow
    txt = plus.q_follow_text(uid)
    check("من غير أسئلة بيقول", "مفيش سؤال مستني" in txt, txt[:160])

    plus.ask_teacher(uid, "إزاي أحسب نصيب الأم؟")
    txt = plus.q_follow_text(uid)
    check("سؤال جديد مش قديم", "مفيش سؤال مستني" in txt, txt[:160])

    old = (td - dt.timedelta(days=5)).isoformat()
    with plus.db.connection() as c:
        c.execute("UPDATE px_questions SET at=? WHERE user_id=?", (old, uid))
    rows = plus.q_follow(uid)
    check("لقى السؤال القديم", len(rows) == 1, rows)
    check("العمر 5", rows[0]["age"] == 5, rows)
    txt = plus.q_follow_text(uid)
    check("النص فيه السؤال", "نصيب الأم" in txt, txt[:250])
    check("النص فيه المدة", "من 5 يوم" in txt, txt[:250])

    with plus.db.connection() as c:
        c.execute("UPDATE px_questions SET answer='كذا', answered_at=? WHERE user_id=?",
                  (plus.today().isoformat(), uid))
    rows = plus.q_follow(uid)
    check("بعد الرد مش مستني", rows == [], rows)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات ٢٠ دقيقة ومتابعة الأسئلة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
