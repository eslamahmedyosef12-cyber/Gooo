#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /quizhour + /mistakeage + /mockgap في كوريو."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-qh-")
os.environ["DB_PATH"] = str(Path(TMP) / "qh.db")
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


def iso_utc(days_ago=0, hour=9):
    d = dt.datetime.utcnow() - dt.timedelta(days=days_ago)
    return d.replace(hour=hour, minute=0, second=0, microsecond=0).isoformat(sep=" ")


def main():
    plus.db.init_db()
    plus.ensure()
    uid = 8101
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")

    # ---------- 1) ساعة التمرين
    txt = plus.quiz_hour_text(uid)
    check("من غير تمرين بيقول", "٣ إجابات" in txt, txt[:160])

    with plus.db.connection() as c:
        # ساعة ٩ الصبح: ٥ صح من ٥
        for i in range(1, 6):
            c.execute("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct,answered_at) "
                      "VALUES(?,?,?,?,?)", (uid, 1, i, 1, iso_utc(1, 9)))
        # ساعة ٢٣: ١ صح من ٥
        for i in range(6, 11):
            c.execute("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct,answered_at) "
                      "VALUES(?,?,?,?,?)", (uid, 1, i, 1 if i == 6 else 0, iso_utc(2, 23)))

    hist = plus.quiz_hour(uid)
    check("فيه ساعتين", len(hist) >= 2, hist)
    txt = plus.quiz_hour_text(uid)
    check("بيقول أعلى دقة", "أعلى دقة" in txt, txt[:200])
    check("النص فيه 100%", "100%" in txt, txt[:300])
    check("فيه فرق الساعتين", "بتغلط أكتر" in txt, txt[:400])
    check("فيه الإجمالي", "سؤال" in txt, txt[:400])

    # ---------- 2) عمر الأخطاء
    txt = plus.mistake_age_text(uid)
    check("من غير أخطاء بيقول", "مفيش أخطاء" in txt, txt[:140])

    t = plus.today()
    with plus.db.connection() as c:
        rows = [
            (uid, 1, 1, 2, 0, (t - dt.timedelta(days=2)).isoformat()),
            (uid, 1, 2, 3, 0, (t - dt.timedelta(days=15)).isoformat()),
            (uid, 2, 1, 4, 0, (t - dt.timedelta(days=60)).isoformat()),
            (uid, 2, 2, 1, 1, (t - dt.timedelta(days=90)).isoformat()),
        ]
        for r in rows:
            c.execute("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
                      "VALUES(?,?,?,?,?,?)", r)

    buckets, oldest = plus.mistake_age(uid)
    check("مجموع ٣ مفتوحة", sum(buckets.values()) == 3, buckets)
    check("فيه منسي", buckets["منسي"] == 1, buckets)
    check("المنسي أول واحد", oldest[0]["level"] == 2 and oldest[0]["age"] >= 45, oldest[:1])
    txt = plus.mistake_age_text(uid)
    check("بيحذر من المنسي", "٤٥ يوم" in txt, txt[:300])
    check("فيه أمر السؤال", "/mistake 2 1" in txt, txt[:400])

    # ---------- 3) تمرين مقابل امتحان
    txt = plus.mock_gap_text(uid)
    check("فيه دقة التمرين", "دقة التمرين" in txt, txt[:200])
    check("بيطلب امتحان تجريبي", "/mock" in txt, txt[:300])

    with plus.db.connection() as c:
        c.execute("INSERT INTO px_mock(user_id,picked,answers,started,deadline,state,score,total) "
                  "VALUES(?,?,?,?,?,?,?,?)",
                  (uid, "{}", "{}", iso_utc(3, 20), iso_utc(3, 21), "done", 3, 10))
    d = plus.mock_gap(uid)
    check("محاكاة 30%", d["mock"] is not None and int(round(d["mock"])) == 30, d)
    txt = plus.mock_gap_text(uid)
    check("بيقول بتتمرن أحسن", "بتتمرن أحسن" in txt, txt[:400])

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات ساعة التمرين وعمر الأخطاء والفجوة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
