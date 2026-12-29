#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examwins و /examkitbuy في كوريو."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-ew2-")
os.environ["DB_PATH"] = str(Path(TMP) / "ew2.db")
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
    uid = 8061
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")
    td = plus.today()

    d = plus.exam_wins(uid)
    check("من غير نشاط", d["mocks"] == 0 and d["answered"] == 0, d)
    txt = plus.exam_wins_text(uid)
    check("النص بيطلب تسجيل", "ما سجلتش" in txt, txt[:300])

    plus.exam_checkin(uid)
    with plus.db.connection() as c:
        for i in range(1, 5):
            c.execute("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct,answered_at) "
                      "VALUES(?,?,?,?,?)", (uid, 1, i, 1 if i <= 3 else 0, td.isoformat()))
        c.execute("INSERT INTO px_mock(user_id,state,started,deadline,score,total,picked,answers) "
                  "VALUES(?,?,?,?,?,?,?,?)",
                  (uid, "done", td.isoformat() + "T10:00", td.isoformat() + "T10:30",
                   8, 10, "[]", "{}"))

    d = plus.exam_wins(uid)
    check("عدّ المحاكاة", d["mocks"] == 1, d)
    check("عدّ الأسئلة", d["answered"] == 4, d)
    check("عدّ الصح", d["correct"] == 3, d)
    check("عدّ أيام المذاكرة", d["study_days"] == 1, d)
    txt = plus.exam_wins_text(uid)
    check("النص فيه المحاكاة", "محاكاة خلصتها" in txt, txt[:400])
    check("النص فيه النسبة", "75%" in txt, txt[:400])

    # قايمة الشنطة
    path, info = plus.exam_kit_buy(uid)
    check("فيه نواقص", bool(path), info)
    if path:
        body = Path(path).read_text(encoding="utf-8")
        check("فيه عنوان", "قايمة الشنطة الناقصة" in body, body[:120])
        check("فيه عناصر", "[ ] 1." in body, body[:400])

    kit = plus.kit_items(uid)
    for i in range(1, len(kit) + 1):
        plus.kit_done(uid, i)
    path2, info2 = plus.exam_kit_buy(uid)
    check("لما تكمل مفيش ملف", path2 is None and "كاملة" in info2, info2)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات حصيلة الأسبوع وقايمة الشنطة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
