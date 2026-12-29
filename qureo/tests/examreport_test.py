#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examreport و /examweekfile في كوريو."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-er2-")
os.environ["DB_PATH"] = str(Path(TMP) / "er2.db")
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
    uid = 8031
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")
    td = plus.today()

    txt = plus.exam_report_text(uid)
    check("من غير امتحان بيقول", "مفيش امتحان" in txt, txt[:140])

    plus.set_level_exam(uid, 1, (td + dt.timedelta(days=5)).isoformat())
    d = plus.exam_report(uid)
    check("لقى المستوى", d is not None and d["lv"] == 1, d)
    check("فاضل 5 أيام", d["days"] == 5, d)
    check("فيه جاهزية", d["score"] is not None, d)

    plus.exam_checkin(uid)
    d = plus.exam_report(uid)
    check("السلسلة 1", d["streak"] == 1, d)

    txt = plus.exam_report_text(uid)
    check("النص فيه الجاهزية", "جاهزيتك" in txt, txt[:300])
    check("النص فيه الأخطاء", "أخطاء مفتوحة" in txt, txt[:300])
    check("النص فيه السلسلة", "سلسلة المذاكرة" in txt, txt[:400])

    low = d["score"]
    with plus.db.connection() as c:
        for i in range(1, 6):
            c.execute("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered) "
                      "VALUES(?,?,?,?,0)", (uid, 1, i, 2))
    d2 = plus.exam_report(uid)
    check("الجاهزية نزلت بالأخطاء", d2["score"] < low, (low, d2["score"]))
    txt = plus.exam_report_text(uid)
    check("بيقول أضعف حاجة", "أضعف حاجة" in txt, txt[:500])

    # ملف الأسبوع
    path, info = plus.exam_week_file(uid)
    check("الملف اتعمل", bool(path) and os.path.exists(path), info)
    check("اسم الملف", info == "exam_week.txt", info)
    if path:
        body = Path(path).read_text(encoding="utf-8")
        check("فيه المستوى", "مستوى 1" in body, body[:200])
        check("فيه الأخطاء", "أخطاء مفتوحة" in body, body[:400])

    plus.set_level_exam(uid, 1, (td + dt.timedelta(days=30)).isoformat())
    path2, info2 = plus.exam_week_file(uid)
    check("من غير امتحانات قريبة", path2 is None, info2)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات تقرير التحضير وملف الأسبوع ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
